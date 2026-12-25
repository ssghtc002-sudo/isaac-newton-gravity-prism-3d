# S3-19 — "Can a Solid Gold Bar Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `can-gold-bar-stop-bullet`
- **Status:** **Pre-Production + Broadcast Audio/Subtitles/Contract LOCKED — Ready for Step 2 (Modal EEVEE Animatic)**
- **SSOT Module:** [`src/p19_contract.py`](src/p19_contract.py) (`FPS=60`, `TOTAL_FRAMES=1440`, `24.00s`, `1080×1920`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

---

## 1. Zero-Clone Creative DNA & Verified Ballistic Science
1. **Lighting Mode:** Mode D Luxury Bank Gold Vault Noir (`studio_small_09` 4K `.exr` HDRI for razor-sharp 24k gold & gunmetal reflections + warm `3200K` overhead vault track spots vs cool `6800K` security rim lights + constant hero Glock key/rim so post-flash frames never black out).
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair) — appears in Beat 3 (fingernail scratch on 24k corner) and Beat 6A/6B (27-lb gold bar chest-armor slump payoff).
4. **Verified Physics & Ballistics:**
   - **LBMA Good Delivery Gold Bar:** `400 troy oz` = **12.44 kg (27.4 lbs)**, valued at **>$1,000,000**; trapezoidal bullion ingot (`250 × 82 × 52 mm` upright on steel ballistic cradle).
   - **Hardness:** Pure 24-karat gold (`999.9 FINE`) measures **Mohs 2.5** — identical to a human fingernail (**Mohs 2.5**), so a 9×19mm FMJ (`115gr`, `360 m/s`, `480 J`) does **not** ricochet or throw steel sparks; it punches straight in, plastically displacing curled clay-like gold petals.
   - **Density:** Gold density is **19.32 g/cm³** vs mild steel **7.85 g/cm³** (**2.46× ≈ 2.5× denser than steel**, `1.7×` denser than lead). Hydrodynamic drag in ultra-dense soft gold mushrooms the 9mm and buries it dead at **~28 mm depth** (`54%` through one `52 mm` bar), leaving `24 mm` of untouched solid gold behind it.
5. **Hero Money-Shot:** Ultra-slow-mo peeling of bright 24k gold like clay → circular 72-seg optical X-ray cutaway showing 2.5× dense gold packing flattening the 9mm to a dead stop halfway inside one bar (exact `300ms` `0.00000` BGM silence) → pull back to our hero slumping deadpan under the 27-lb cratered gold bar strapped to his chest.

---

## 2. Locked Script (73 words, `15/15` Checklist, `24.00s @ 60fps`)
> *"Shoot a solid gold bar, and a 9mm won't ricochet. You'd expect steel sparks, but it punches straight in. Slow it down to see why. Pure 24-karat gold is as soft as your fingernail. The bullet carves a deep crater, peeling gold like clay. Yet gold is 2.5 times denser than steel. That weight buries the slug dead inside one bar. Still, a 27-pound, million-dollar bar makes the worst body armor on Earth."*

- **Speech-Free Zones:** `0.00..0.46s` (0ms 9mm gunshot + brass), `17.40..17.70s` (exact `300ms` digital BGM silence around `bullet_stop=f1056`), `22.88..24.00s` (`1.12s` silent comic slump hold; subtitles drop `<= 22.88s`).

---

## 3. Verified Real CC0 / Free Asset & PBR Sources (`src/cc0_assets.py`)
| Role | Source | Asset ID / Name | Usage |
| :--- | :--- | :--- | :--- |
| **Hero Gun** | Studio Asset Bank | `assets/goyal_zev_glock_master.blend` | `GOYAL S MO` ZEV/TTI Glock 9mm + 9mm FMJ + brass |
| **Hero Actor** | Studio Asset Bank | `assets/goyal_hero_master.blend` | Fingernail scratch hand (Beat 3) & chest-armor slump (Beat 6) |
| **Vault HDRI** | Poly Haven (`hdris`) | `studio_small_09` (4K `.exr`) | Primary IBL for crisp 24k bullion & brushed steel reflections |
| **Gold Bar Ref** | Blendkit (`model`) | `030f105f-3d05-4548-a467-03debee7a2f2` (`12.5kg fine gold block`) | Exact 400oz Good Delivery bar proportion & stamp reference |
| **Vault Bullion** | Blendkit (`model`) | `6c707e58-f0e1-440e-9861-fcb0b7484294` (`Gold Bars 6x 1000g`) | Background vault rack bullion stacks |
| **Gold PBR** | Blendkit (`material`) | `5a932113-9a23-422e-8dc9-5466576fe601` (`Gold metal (Imperfections)`) | 24k micro-scratched bullion shader + AmbientCG `Metal048A` |
| **Ballistic Bench** | Blendkit (`model`) | `b8cc89f6-a847-4ce4-901c-5e62782b2ea8` (`Stainless steel table`) | Heavy vault steel test bench |
| **Vault Safe/Rack** | Blendkit / Poly Haven | `2162ad1b-5b55-4a80-8e99-eea5937a3a03` (`Digital Safe`), `worn_metal_rack` | Background vault fixtures |
| **Vault Steel/Walls** | Poly Haven (`textures`) | `metal_plate`, `blue_metal_plate`, `concrete_wall_003` (2K PBR) | Vault armor panels & reinforced concrete upper arch |
| **Vault Floor** | Poly Haven (`textures`) | `granite_tile` / `large_floor_tiles_02` (2K PBR) | Dark polished bank vault tile floor |
| **Foley SFX** | Studio Library (`assets/sfx_library/`) | 100% real CC0 WAVs via `studio_sfx_engine` | `gunshot_9mm_crack_0ms`, `metal_clank_heavy`, `metal_scrape_slide`, `mud_squelch`, `metal_tear_rupture`, `punch_hit_heavy`, `cinema_sub_drop` |
| **Orchestral BGM** | FluidSynth (`FluidR3_GM.sf2`) | `audio/samples/bgm_goldbar_v1.ogg` | Heist vibraphone/pizzicato → cello/brass density thriller → `300ms` silence → tuba slump |

---

## 4. 10-Beat Single-Scene Timeline (`1440f @ 60fps`, VO-Synced)
| Beat | Frames | Time (s) | Shot & Action |
| :--- | :---: | :---: | :--- |
| `1A_GLOCK_MACRO` | `1–78` | `0.00–1.30` | `68mm` macro `GOYAL S MO` Glock 9mm live fire (`f2`), amber plume, brass eject (`f16`) |
| `1B_BULLET_FLIGHT_BAR` | `79–210` | `1.30–3.50` | Front-3/4 Bullet-Cam tracking 9mm supersonic cone across vault bench toward 24k gold bar |
| `1C_LIVE_PUNCH_IN` | `211–366` | `3.50–6.10` | `54mm` impact (`f276`): zero steel sparks, 9mm punches straight into gold face |
| `2_REWIND_TRACK` | `367–450` | `6.10–7.50` | Coaxial rewind (`f372–438`) pulling bullet out of crater back to front air gap |
| `3_FINGERNAIL_SCRATCH` | `451–624` | `7.50–10.40` | Macro hero thumb/fingernail scratching soft Mohs-2.5 24k corner (`f528`) |
| `4A_CLAY_CRATER_PEEL` | `625–792` | `10.40–13.20` | Ultra-slow-mo re-impact (`f636`) carving deep crater, peeling bright gold petals like clay (`f720`) |
| `4B_DENSITY_XRAY` | `793–966` | `13.20–16.10` | `+X` optical X-ray lens (`f798`): 2.5× dense gold core vs steel ref (`f864`) slows slug |
| `5_DEAD_STOP_XRAY` | `967–1134` | `16.10–18.90` | `116mm` X-ray climax: mushroomed slug (`f996`) dies at `28mm` (`f1056`) inside `300ms` silence (`f1044–1062`) |
| `6A_ARMOR_STRAP_HERO` | `1135–1266` | `18.90–21.10` | Front-3/4 vault pull-back: hero with cratered 27-lb gold bar strapped to chest (`f1140`), strap strains (`f1212`) |
| `6B_SLUMP_PAYOFF` | `1267–1440` | `21.10–24.00` | Deadpan comedy slump (`f1272–1356`) under 27-lb chest load + `1.12s` silent hold |

---

## 5. Broadcast Audio & QA Gates
- **Master Audio:** `audio/output/master_audio.wav` (`24.0000s`, `48 kHz`, `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO_SNR >= +6.0 dB`, `0.00000` peak across `17.40..17.70s`, `0` synth Foley violations).
- **Subtitles:** `subtitles/subtitles.ass` (`1080×1920`, `DejaVuSans-Bold`, `62 px`, `MarginV=410` → `Y=1510 px`, 1–4 word Natural Sentence Case, ends `<= 22.88s`).
- **QA Stills:** `71` hero frames (`QA_HERO_FRAMES`: every `0.5s` + 23 exact action peaks) + `SUBTITLE_QA_FRAMES = (90, 690, 1290)`.
