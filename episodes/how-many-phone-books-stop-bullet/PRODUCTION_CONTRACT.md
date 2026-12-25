# S3-14 — "How Many Phone Books Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-phone-books-stop-bullet`
- **Status:** **Pre-Production + Broadcast Audio & SSOT Contract LOCKED — Ready for Step 2 (Modal EEVEE Animatic)**
- **SSOT Module:** [`src/p14_contract.py`](src/p14_contract.py) (`60 fps`, `1440 frames`, `24.00 s`, `1080×1920`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Zero-Clone Creative DNA & Verified Ballistics
1. **Lighting Mode:** Mode C/D Ballistic Garage Workshop — Poly Haven `skylit_garage` 4K `.exr` HDRI (`aircraft_workshop_01` alternate) + warm `3200K` overhead industrial shop pendant vs cool `6800K` garage skylight rim + constant hero key/rim on the ZEV Glock so post-flash frames stay razor-lit (`0` blackouts).
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair), standing upright (`Z_CHEST_LINE = 1.240 m`, `HERO_EYES_Z = 1.630 m`).
4. **Verified Science & Dimensions:**
   - Standard US Metro Yellow Pages phone book: `0.220 m (W) × 0.044 m (T) × 0.278 m (H)` (~1,100 thin newsprint pages, `~2.15 kg / 4.75 lb` each).
   - Live range tests (MythBusters, DemolitionRanch, Paul Harrell, Edwin Sarkissian) verify a 9×19mm 115gr FMJ (`~355 m/s`) shreds 2 duct-taped chest books and rips clean through 6 dry phone books.
   - Clamping **8 phone books tight with zero air gaps** (`0.352 m` thick, `~17.2 kg / 38 lb`) forces the spinning 9mm nose to shear thousands of newsprint sheets sequentially; shredded wood-pulp fibers pack tightly into a wide **blunt paper plug** on the copper tip, and cumulative inter-page friction drags the plug to a **dead stop deep inside Book #8** (`Y_BULLET_STOP = 1.126 m`, `14 mm` unpierced rear cushion).
5. **Hero Money-Shot:** Centered `114–122 mm` circular optical X-ray cutaway (`r = 38 mm`) tracking L-to-R through clamped Yellow Pages strata as sheared paper fibers pack a dense blunt plug onto the spinning 9mm copper tip → Book #8 dead stop (`300 ms` exact `0.00000` BGM silence at `f1086..1104`) → hero's triumphant *"finally bulletproof"* grin turning into a knee-buckling heavy shuffle under 38 lbs of strapped phone books.

## 2. Locked Script (72 words, 15/15 Checklist, 24.00s @ 60fps)
> Taping two phone books to your chest won't stop a bullet. A 9mm round rips straight through six of them. So rewind, and press eight books tight with zero gaps. As the bullet drills in, every page shaves off speed. Shredded paper jams into its nose, forming a blunt plug. Friction drags that plug to a dead stop inside book eight. You're finally bulletproof. Good luck lifting all eight just to walk.

## 3. 10-Beat 9:16 Shot List & VO-Synced Timeline (`FPS = 60`, `1440f`)
| Beat | Frames | Time (s) | Camera & Action | Key `EV` |
|---|---|---|---|---|
| `1A_GLOCK_MACRO` | `1–78` | `0.00–1.30` | 66–70mm macro `GOYAL S MO` Glock live fire (`0ms` speech-free `0.00–0.46s`), recoil + brass | `shot1_fire=2`, `brass_casing_1=16` |
| `1B_CHEST_TWO_BOOKS` | `79–192` | `1.32–3.20` | Front-3/4 standing hero, 2 duct-taped Yellow Pages pierced with yellow confetti burst | `two_books_hit=172` |
| `1C_SIX_BOOKS_RIP` | `193–342` | `3.22–5.70` | Front-3/4 ballistic line: 9mm rips clean through 6 clamped phone books, rear plume | `six_books_entry=224`, `six_books_exit=316` |
| `2_REWIND_TRACK` | `343–438` | `5.72–7.30` | Coaxial front-3/4 time-rewind sucking bullet & yellow paper scraps back to Glock muzzle | `rewind_start=348`, `rewind_end=428` |
| `3_EIGHT_BOOK_STACK` | `439–564` | `7.32–9.40` | Elevated front-3/4: 8 thick phone books slam zero-gap tight onto chest/bench rig | `stack_start=444`, `stack_lock=556` |
| `4A_SHOT2_BULLET_CAM` | `565–650` | `9.42–10.83` | Speech-free Shot 2 fire → 40° 3/4 Bullet-Cam (`>=0.29 m` clear of Book #1 at cut) | `shot2_fire=572`, `bullet_cam_2=590` |
| `4B_XRAY_PAPER_PLUG` | `651–978` | `10.85–16.30` | Centered `114–122mm` optical X-ray L-to-R: pages shave speed → blunt paper plug forms | `xray_start=652`, `plug_form=840`, `xray_end=972` |
| `5_BOOK8_DEAD_STOP` | `979–1194` | `16.32–19.90` | Macro Book #8 cutaway: friction drags plug to dead stop (`300ms` exact silence), slight bulge | `bgm_silence_start=1086`, `bullet_stop=1098`, `bgm_resume=1104` |
| `6A_PROUD_REVEAL` | `1195–1272` | `19.92–21.20` | Front-3/4 torso/face: hero inspects smoking unpierced 8-book armor with relieved grin | `stare_beat=1204` |
| `6B_HEAVY_WALK_PAYOFF` | `1273–1440` | `21.22–24.00` | 3/4-body comedy reveal: hero hunches & wobbles trying to walk under 38-lb brick (`1.28s` hold) | `walk_attempt=1284`, `knees_buckle=1344` |

## 4. Verified Studio Bank & Real CC0 Asset Sources (`src/cc0_assets.py`)
- **Studio Master `.blend` Bank (`src/asset_bank.py`):**
  - `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` ZEV/TTI Glock 9mm + 9×19mm FMJ bullet & brass casing).
  - `assets/goyal_hero_master.blend` (75k-vert rigged MPFB2 hero with 20 FACS & groomed hair).
- **Verified Poly Haven HDRI (4K `.exr`, CC0):** `skylit_garage` (primary workshop IBL), `aircraft_workshop_01` (alternate industrial bay).
- **Verified Poly Haven 3D Models (CC0 `.gltf`):**
  - `wooden_table_02` / `WoodenTable_01` (heavy timber ballistic test bench)
  - `steel_frame_shelves_01` & `wooden_bookshelf_worn` (background workshop shelving)
  - `book_encyclopedia_set_01` & `decorative_book_set_01` (background spare phone-book/reference piles)
  - `binder_notebook` (bench prop)
- **Verified AmbientCG 2K/4K PBR Materials (CC0):**
  - **Phone Books & Shredded Plug:** `Paper006` (warm yellowed newsprint pages & deckle block edges), `Paper003` (creased shredded paper plug / white-pages contrast), `Paper005` & `Cardboard002` (satin yellow/black phone-book cover stock).
  - **Duct Tape & Clothing:** `Fabric086` (reinforced silver duct-tape scrim weave & hero workwear cotton).
  - **Garage Workshop Set:** `Concrete048` & `Concrete034` (workshop floor & walls), `Bricks105` (industrial brick rear accent wall), `Wood096` / `Wood098` (workbench & clamping blocks), `Metal064` (steel C-clamps, threaded tie-rods & shelving).

## 5. Broadcast Audio & Pixel-Locked Subtitle Contract
- **VO:** `en-US-BrianNeural`, 100% waveform-anchored (`0.00–0.46 s` speech-free hook, `9.70–10.84 s` speech-free Shot 2 + Bullet-Cam, `18.10–18.40 s` exact `300 ms` silence, `>= 1.28 s` silent comedy finale).
- **SFX:** 100% real CC0 WAVs from `assets/sfx_library/` via `studio_sfx_engine` (`0` synth violations via `audit_sfx_script()`): `gunshot_9mm_crack_0ms`, `gun_click_sear`, `gun_cock_slide`, `brass_casing_drop`, `bullet_cam_whoosh_0ms`, `paper_shred_pop_0ms`, `fabric_whip_flapping`, `wood_creak_snap`, `punch_hit_heavy`, `cinema_riser_tension`, `cinema_sub_drop`.
- **BGM:** Multi-track FluidSynth MIDI (`FluidR3_GM.sf2`) → cached `audio/samples/bgm_phonebooks_v1.ogg` (`130 BPM` gritty industrial garage pizzicato/marimba groove → driving cello/timpani X-ray tension → exact `300.0 ms` `0.00000` silence → deadpan tuba/pizzicato heavy-walk comedy payoff).
- **Master Target:** `-14.0 ± 0.15 LUFS`, True Peak `<= -1.5 dBFS`, `VO_SNR >= +6.0 dB`, exact `24.0000 s` @ `48 kHz` stereo (`*_stem.wav` auto-cleaned).
- **Subtitles (`subtitles/subtitles.ass`):** `1080×1920`, `DejaVuSans-Bold.ttf`, `62 px`, `margin_v = 410` (**`Y = 1510 px`**), `1–4` word Natural Sentence Case single-line cards, `#FFFFFF` + `3.5 px` `#000000` outline, ending `<= 22.72 s`.
