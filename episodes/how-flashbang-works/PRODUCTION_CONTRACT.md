# PRODUCTION CONTRACT — `how-flashbang-works` (#12, V19 Native 4K)

- **Episode Slug:** `how-flashbang-works`
- **Title:** How a Flashbang Blinds & Stuns You
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1800` frames (`30.00 s`)
- **Audio Version:** `v1_flashbang_works_30s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/flashbang_contract.py`](src/flashbang_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode D — Dark Concrete Tactical Breach Room** (`studio_small_09.exr` 4K HDRI metallic reflections + cool slate concrete shadows `sRGB (10, 14, 22)` vs warm `2800 K` caged breach work-light practical) dramatically punctured by an ultra-bright **7-million-candela magnesium white-gold optical flash** (`AgX` calibrated amber-gold core -> searing optical white-out) and high-contrast glowing anatomical macro chambers (retina photoreceptors + inner-ear semicircular canal endolymph).
2. **Hero Signature Money-Shot:** True-scale **US M84 Stun Grenade** (`133 mm` tall × `44 mm` hexagonal matte-steel body, machined solid wall-thickness `-Y` cutaway, circular side vent holes, M201A1 fuze with pull pin, spring-loaded safety lever, striker hammer, and 1.5s pyrotechnic delay column) delivering a **4-Stage Sensory Climax**:
   - **Intact Hexagonal Steel Body + Circular Vent Eruption:** Magnesium powder flashes violently inside while the thick steel casing stays 100% intact (ZERO deadly shrapnel); cutaway locks shut before blinding light and superheated gas erupt through all circular side vents.
   - **7-Million-Candela Retina Bleaching:** Macro dive through the tactical test dummy's pupil onto the curved photoreceptor retina as photons overload every rod and cone, bleaching rhodopsin into pure white.
   - **175-dB Inner-Ear Acoustic Slam & Semicircular Canal Fluid Slosh:** Overpressure acoustic wave rattles the eardrum and violently sloshes glowing endolymph balance fluid inside the 3 semicircular canals.
   - **YouTube-Safe `@zackdfilms` Comedic Off-Balance Drop:** Pullback to the breach room as the disoriented dummy pinwheels off-balance and drops onto a padded tactical training mat with a crisp mat thud.
3. **Exact Director-Approved Verbatim Script (`87 words`, `30.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +6%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.13 s`):** *"Pull a flashbang's pin, and the spring-loaded lever snaps away. A striker sparks a fuse burning for one and a half seconds."*
   - **B2 (`6.32–12.93 s`):** *"Inside, magnesium powder flashes violently, yet the steel body stays intact. Not a single piece of deadly shrapnel flies out."*
   - **B3 (`13.38–21.78 s`):** *"Instead, blinding light and hot gas blast through circular side holes. Seven million candela instantly overloads and bleaches your retina, turning everything pure white."*
   - **B4 (`21.96–29.30 s`):** *"At the same instant, a 175-decibel sound blast slams your inner ear. It violently sloshes your balance fluid until you drop."*
4. **Orchestral & Real-Foley Sonic Palette:** Dark suspenseful C-minor / Phrygian orchestral strings, contrabass, muted French horns, low brass, timpani, and subtle high-register tinnitus shimmer tension (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_flashbang_works.ogg`) with **exact `300 ms` true digital BGM silence (`f = 784..802`, peak `0.00000`)** right before the deafening M84 blast; layered real CC0/PD Foley (`pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`) for steel pin yank, spring lever ping, striker click + 1.5s sizzling delay fuse, crisp flashbang blast, brief artistic ringing ear-whoosh, liquid inner-ear slosh swoosh, and comedic tactical-mat drop thud.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through machined wall-thickness cutaway, sparkling 1.5s delay column, intact steel stress ring, circular-hole vent jets, retinal photopigment bleach wave, and oscillating vestibular fluid. Official channel mark **`"M84 // GOYAL S MO"`** physically stenciled on the front `-Y` flat of the hexagonal steel grenade body at `(0.000, -0.0225, 1.044)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1800` @ `60 fps`, `30.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_PIN_LEVER_FUSE` | `1..380` | `0.00–6.33` | Mode D macro (`68→82 mm, f/2.4`): steel pull pin yanks free (`f=57..114`), spring-loaded safety lever snaps & tumbles away (`f=141`), striker hammer clicks primer (`f=198`), sparking the 1.5s pyrotechnic delay fuse burning down inside the cutaway (`f=220..376`) | `pin_pull=57`, `pin_clear=114`, `lever_snap=141`, `striker_click=198`, `fuse_spark=220`, `fuse_burn_end=376` |
| `B2_MAGNESIUM_INTACT_BODY` | `381..801` | `6.35–13.35` | Tight cutaway chamber (`82→56 mm`): magnesium powder core flashes violently inside (`f=472`) while thick hexagonal steel body stays 100% intact with zero fragmentation (`f=601`); cutaway door seals cleanly shut (`f=720..774`) exposing `"M84 // GOYAL S MO"` → **exact `300 ms` BGM silence (`f=784..802`)** | `magnesium_ignite=472`, `steel_ring_stress=601`, `cutaway_close_start=720`, `cutaway_sealed=774`, `bgm_silence_start=784`, `bgm_resume=802` |
| `B3_VENT_BLAST_RETINA_BLEACH` | `802..1314` | `13.37–21.90` | **Optical Climax (`50→90 mm`)**: deafening M84 blast erupts blinding light & superheated gas jets through circular side holes (`f=802..1033`), then dives through the dummy's eye (`f=1034`) onto the curved retina as 7M candela floods rods & cones (`f=1139`), bleaching vision pure white (`f=1288`) | `flashbang_detonate=802`, `vent_jets_peak=925`, `retina_dive=1034`, `retina_overload=1139`, `retina_whiteout=1288` |
| `B4_175DB_EAR_SLOSH_DROP` | `1315..1800` | `21.92–30.00` | **Acoustic & Balance Payoff (`78→36 mm`)**: 175-dB sound wave slams eardrum & ossicles (`f=1528`) with brief artistic ear-whoosh shimmer (`f=1560`), violently sloshing glowing endolymph balance fluid inside the 3 semicircular canals (`f=1641`); pulls back to breach room as off-balance dummy stumbles (`f=1672`) and drops onto tactical crash mat (`f=1741`) beside smoking `"M84 // GOYAL S MO"` | `ear_shockwave_hit=1528`, `tinnitus_shimmer=1560`, `canal_fluid_slosh=1641`, `dummy_stumble=1672`, `dummy_mat_thud=1741` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (US M84 Stun Grenade)
- **Tactical Breach Room:** Dark reinforced concrete room `X = -3.2..+3.2 m`, `Y = -2.2..+4.2 m`, floor `Z = 0.0 m`, ceiling `Z = 3.1 m`; camera stays on `-Y`/`-X` looking `+Y`.
- **Hero M84 Stun Grenade:** Centered at `(0.0, 0.0, 1.050)`; total height `133 mm` (`Z = 0.992..1.125 m`), hexagonal steel body `44 mm` OD (`R = 0.022 m`), machined solid wall thickness `4.2 mm`, circular vent ports (`R = 4.5 mm`) arrayed across all 6 hex flats; brand stencil **`"M84 // GOYAL S MO"`** on front `-Y` hex flat at `(0.000, -0.0225, 1.044)`.
- **M201A1 Fuze Assembly:** Fuze collar `Z = 1.092..1.135 m`; cotter pin ring on `-X` (`-0.028, 0.0, 1.112`), safety spoon on `+X` (`+0.024, 0.0, 1.108`), internal 1.5s pyrotechnic delay column `Z = 1.102..1.052 m`.
- **Tactical Test Dummy & Crash Mat:** Standing at `(0.0, 1.850, 0.0)` facing `-Y`; head center `(0.0, 1.840, 1.620)`, left eye macro target `(-0.032, 1.765, 1.635)`, curved retina interior `(-0.032, 1.789, 1.635)`, inner-ear semicircular canals `(-0.068, 1.840, 1.622)`; padded tactical training mat centered at `(0.0, 2.450, 0.0)`, `top_z = 0.180 m`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `studio_small_09` (4K metallic dark studio/breach reflections) + `kloppenheim_06_puresky` (subtle cool corridor fill).
- **2K Box-Projected PBR Materials:** `Metal009` (parkerized hexagonal matte gunmetal M84 body), `Metal046B` (freshly milled CNC cutaway steel), `Metal051A` (brushed aluminum core), `Metal032` (machined brass M201A1 fuze & striker), `cracked_concrete_wall` (dark concrete breach walls), `concrete_floor_worn_001` (gritty tactical concrete floor), `Leather034D` (tactical crash mat vinyl), `denim_fabric` (dummy tactical gear).
- **Audio Samples (`audio/samples/`):** `bgm_how_flashbang_works.ogg`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`.
- **QA Hero Frames (`8`):** `(75, 290, 560, 845, 1140, 1275, 1635, 1755)`.
