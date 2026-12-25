# S3-18 — "How Many Soda Cans Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-soda-cans-stop-bullet`
- **Episode Code:** `S3-18` · **Contract SSOT:** [`src/p18_contract.py`](src/p18_contract.py)
- **Format:** `1080×1920` (9:16) / Direct 4K `2160×3840 @ 60 fps`, `1440 frames` (`24.0000s`), `Blender 5.3.0` Cycles OPTIX + `AgX - Punchy`
- **Audio & Subtitles:** `audio/output/master_audio.wav` (`48 kHz` stereo, `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO >= +6 dB`) · `subtitles/subtitles.ass` (`Y = 1510 px`, 1–4w Natural Sentence Case)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

---

## 1. Zero-Clone Creative DNA & Verified Science
1. **Lighting Mode:** **Mode C Sunlit Outdoor Range / Patio** — Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K 32-bit `.exr` HDRI) + crisp `0.8°` golden-afternoon rim sun (`4800K`) backlighting translucent amber soda plumes, CO₂ fizz, and gleaming red/silver aluminum shrapnel; constant daylight hero fill so gun & hero stay cleanly modeled on every frame.
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair), standing behind Can #12 (`Z = 0.0 m`), drenched in sticky amber soda droplets & foam clumps in Beat 6B.
4. **Verified Ballistics:** Live range tests (DemolitionRanch / Edwin Sarkissian / Taofladermaus) confirm standard 115gr 9×19mm FMJ (`~360 m/s`) shreds thin `0.11 mm` aluminum walls effortlessly, violently detonating **Cans #1–#9** via hydrodynamic ram pressure (`~800×` air density, incompressible liquid), losing energy and flattening each hit until stopping **dead inside Can #11**, leaving **Can #12 completely sealed**.
5. **Hero Money-Shot:** In-place `72 mm` circular optical X-ray portal filled with translucent fizzy amber soda & CO₂ micro-bubbles slicing through Cans #1–#10 as expanding radial Fresnel hydraulic shockwaves burst cans outward and pancake the spinning 9mm slug until it drops dead inside Can #11 (exact `300 ms` `0.00000` climax silence) → pristine sealed Can #12 → deadpan drenched hero.

---

## 2. Locked Script (73 words, `24.00s @ 60 fps`, `15/15` Checklist)
> "A 9mm bullet slams into twelve sealed soda cans. Thin aluminum barely slows it. Cans one through nine explode like tiny grenades. Rewind that. The metal isn't stopping it. Pressurized soda is 800 times denser than air. Liquid can't compress, so every hit blasts a shockwave outward. Each burst steals speed from the spinning slug. Inside can eleven, the flattened bullet drops dead. Can twelve stays sealed. You're just drenched in sticky soda."

- **Speech-Free Windows:** `0.00..0.46s` (`0 ms` 9mm gunshot + slide + brass), `18.65..18.95s` (exact `300 ms` `0.00000` climax silence before *"drops dead."*), `>= 22.65..24.00s` (`>= 1.35s` silent deadpan drip hold, zero subtitles).

---

## 3. Verified Real CC0 / Studio Asset Sources (`src/cc0_assets.py` + `src/asset_bank.py`)
| Asset Role | Source & Verified ID | Notes |
|---|---|---|
| **Hero 9mm Pistol** | Studio Bank `assets/goyal_zev_glock_master.blend` | `load_goyal_glock()`, embossed `GOYAL S MO` slide, `+90° Z` → `+Y` |
| **Hero Character** | Studio Bank `assets/goyal_hero_master.blend` | Pre-baked MPFB2 + Rigify + 20 FACS + groomed hair |
| **12× Sealed Soda Cans** | Blendkit `0af361f7-0408-4a69-b265-034aa498bd80` ("Drink Can", 1,376f) / `5c26fd8a-59fa-474c-9a4a-3ade20d9190d` ("7UP Soda Can 12oz 355 ml", 1,348f) | Standardized `Ø66×122 mm`, `68 mm` pitch; neutral red-amber `GOYAL COLA` aluminum shader + Voronoi/petal burst shells |
| **Outdoor Shooting Table** | Poly Haven `wooden_picnic_table` (CC0) / `wooden_table_02` (CC0) | Grounded `Z = 0.0`, tabletop `Z = 0.900 m`, spans `Y = [-0.20, 1.02]` |
| **4K 32-Bit Sky HDRI** | Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K `.exr`, CC0) | `apply_hdri_world()` Mode C crisp sunlit outdoor sky |
| **Table / Backstop Wood** | Poly Haven `wood_planks_dirt` & `plywood` (2K/4K PBR, CC0) | Box-projected albedo/roughness/normal (`box_blend=0.25`) |
| **Range Pad & Lawn** | Poly Haven `gravel_embedded_concrete` & `aerial_grass_rock` (CC0) | Ground plane & sunlit suburban/range backdrop |
| **Metal Stand / Hardware** | Poly Haven `metal_plate` (2K PBR, CC0) | Anisotropic brushed aluminum & steel target rail breakup |
| **Foley & BGM** | `assets/sfx_library/` (100% CC0 WAVs via `studio_sfx_engine`) + FluidSynth `FluidR3_GM.sf2` | Zero synthesized Foley (`audit_sfx_script = 0 violations`); cached `audio/samples/bgm_sodacans_v1.ogg` |

---

## 4. 10-Beat 9:16 Shot List (`p18_contract.py` SSOT)
| Beat | Frames (`60fps`) | Time (`s`) | Camera & Visual Action |
|---|---|---|---|
| `1A_GLOCK_MACRO` | `1–84` | `0.00–1.40` | `66→70 mm` macro live-fire on `GOYAL S MO` ZEV Glock (`shot1_fire=f2`), brass eject `f16`, bullet exits muzzle |
| `1B_TWELVE_CANS_LINEUP` | `85–288` | `1.42–4.80` | Front-3/4 stakes down 12 sealed cans (`Y=0.00..0.814`) + hero behind Can #12; Can #1 pierced (`f204`) |
| `1C_NINE_CANS_EXPLODE` | `289–432` | `4.82–7.20` | Side-3/4 domino detonations of Cans #1–#9 (`f294..414`), blooming aluminum petals & amber soda geysers |
| `2_REWIND_TRACK` | `433–536` | `7.22–8.93` | Coaxial rewind (`f436..526`): foam & petals snap back into intact cans as 9mm zips back to Glock muzzle |
| `3_BULLET_CAM_ENTRY` | `537–636` | `8.95–10.60` | Shot 2 relaunch (`f540`) → locked Bullet-Cam (`d(cam-bullet)/df=0`) with Mach cone racing into Can #1 (`f624`) |
| `4A_XRAY_SHOCKWAVE` | `637–882` | `10.62–14.70` | **Money-Shot:** `72 mm` circular X-ray (`f640`) through Cans #1–#6; radial Fresnel hydraulic shockwaves burst walls |
| `4B_XRAY_MUSHROOM_DRAG` | `883–1014` | `14.72–16.90` | Macro X-ray through Cans #7–#10 (`xray_end=f1008`); spinning 9mm flattens/pancakes & decelerates each burst |
| `5_CAN11_DEAD_STOP` | `1015–1182` | `16.92–19.70` | Cutaway Can #11 + intact Can #12; **300ms silence (`f1119..1137`)** → flattened slug drops dead in Can #11 (`f1131`) |
| `6A_CAN12_SEALED` | `1183–1254` | `19.72–20.90` | Rack-focus macro onto glistening, condensation-beaded, completely sealed Can #12 (`f1186`) |
| `6B_DRENCHED_HERO_PAYOFF` | `1255–1440` | `20.92–24.00` | Front-3/4 pull-back to unharmed hero holding Can #12, drenched in sticky amber soda drips + deadpan blink (`f1344`) |

---

## 5. Key Spatial Constants & Quality Gates
- **Ballistic Axis:** `X = 0.0`, `Z_TABLE_TOP = 0.900 m`, `Z_LINE = 0.961 m` (exact mid-height of `122 mm` cans), `Y_MUZZLE = -1.100 m`.
- **12-Can Row:** `CAN_RAD = 0.033 m`, `CAN_HEIGHT = 0.122 m`, `CAN_PITCH = 0.068 m`, `Y_CAN_FIRST_FRONT = 0.000 m`, Can #11 spans `Y = [0.680, 0.746]`, `Y_BULLET_STOP = 0.738 m` (`8 mm` inside Can #11 rear wall), Can #12 spans `Y = [0.748, 0.814]`.
- **Hero Placement:** Standing grounded at `Z = 0.0`, torso `Y = 1.320 m`, eyes `(0.0, 1.210, 1.560)`, crown `Z = 1.710 m`.
- **Hard Guardrails:** Every episode script `<= 350` lines; `0` synthetic Foley calls; exact `300.0 ms` BGM digital silence (`0.00000`); `71` Cycles QA stills + `720`-frame EEVEE motion preview before AWS SageMaker delivery.
