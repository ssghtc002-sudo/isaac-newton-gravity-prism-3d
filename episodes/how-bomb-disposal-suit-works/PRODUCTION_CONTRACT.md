# PRODUCTION CONTRACT — `how-bomb-disposal-suit-works` (#18, V19 Native 4K)

- **Episode Slug:** `how-bomb-disposal-suit-works`
- **Title:** How a Bomb Disposal Suit Saves You
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1920` frames (`32.00 s`)
- **Audio Version:** `v1_bomb_disposal_suit_32s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/eod_contract.py`](src/eod_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Concrete Desert EOD Proving Pad** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.9°` high desert sunlight throwing hard shadows across weathered poured concrete blast slabs, sandbagged blast berms, and olive-drab aramid suit folds), transitioning in-place during Beat 3 into high-contrast translucent anatomical X-ray inside the intact suit without any void teleport.
2. **Hero Signature Money-Shot:** True-scale **Med-Eng EOD-9 Bomb Disposal Suit (`80 lbs / 36.3 kg`, `"EOD // GOYAL S MO"` stenciled angled chest blast plate)** enduring a real-physics 4-layer detonation test inside one continuous proving-ground world:
   - **Outer Flame-Resistant Nomex Flash Barrier** (blistering AgX amber-gold fireball washes over the suit while the self-extinguishing Nomex aramid outer weave blocks `> 1,000 °C` thermal flash),
   - **Multi-Ply Woven Kevlar Shrapnel Catch Cutaway** (clean in-place layered fabric peel reveals high-tensile golden Kevlar plies stretching inward in 60 fps slow-mo to catch supersonic steel shrapnel millimeters before skin),
   - **28 mm Laminated Polycarbonate Visor & `20°` Angled Composite Chest Plate Deflection** (cutaway seals 100% as heavier jagged steel shards spark-ricochet cleanly off-axis away from vital organs),
   - **Invisible Supersonic Overpressure Wave & Barotrauma X-Ray Climax** (**exact `300 ms` `0.00000` BGM silence** -> refractive supersonic Mach overpressure ring sweeps straight through intact armor into translucent X-ray showing air-filled lungs violently squeezed `-34%` and eardrums oscillating to rupture -> pulls out to tracked **EOD Disposal Robot** rolling forward at safe standoff distance).
3. **Exact Director-Approved Verbatim Script (`95 words`, `32.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +9%`, `atempo = 1.000`):**
   - **B1 (`0.08–8.38 s`):** *"Strapping into 80 pounds of heavy armor, a bomb technician faces a live explosive. When it blows, fire-resistant Nomex fabric blocks the blistering flash of heat."*
   - **B2 (`8.64–16.64 s`):** *"Woven Kevlar layers catch supersonic shrapnel before it can pierce skin. A thick visor and angled chest plate deflect bigger shards away from vital organs."*
   - **B3 (`16.92–27.92 s`):** *"Yet even full armor cannot stop the explosion's deadliest hidden threat. An invisible supersonic pressure wave passes straight through the suit. Too close, and it violently squeezes air-filled lungs and ruptures eardrums."*
   - **B4 (`28.20–31.34 s` + `0.66 s` EOD robot payoff):** *"That is why bomb techs still rely on safe distance to survive."*
4. **Orchestral & Real-Foley Sonic Palette:** Tense **E-minor / B-Phrygian industrial-heroic** score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_bomb_disposal_suit_works.ogg`) featuring Contrabass, driving Cello pulse, Tremolo Strings, French Horns, Low Brass/Trombones, Timpani, Industrial Taiko, and Military Snare with **exact `300 ms` true digital BGM silence (`f = 1221..1239`, `20.350..20.650 s`, peak `0.00000`)** immediately before the supersonic pressure wave; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`) synced `±1f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through layered Nomex/Kevlar cutaway peel, stretched aramid weave fibers, spark-ricocheting shards, refractive Mach overpressure ring, and anatomical X-ray lung/eardrum motion. Official channel mark **`"EOD // GOYAL S MO"`** physically stenciled in matte tactical white across the angled composite chest blast plate (`local (0.28, 0.0, 1.34)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1920` @ `60 fps`, `32.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SUIT_STRAPPING_DETONATION` | `1..510` | `0.00–8.50` | Mode C Proving Pad (`78→38→52 mm`): `1A (1..104)` macro buckle strap clink & `"EOD // GOYAL S MO"` angled chest plate; `1B (105..276)` 3/4 wide revealing 80-lb armored tech facing live explosive `4.2 m` ahead; `1C (277..510)` detonation fireball (`f=295`) blocked by fire-resistant Nomex weave (`f=360..460`) | `strap_buckle_clink=12`, `visor_latch_lock=104`, `blast_detonation=295`, `nomex_flash_block=360`, `thermal_flash_peak=460` |
| `B2_KEVLAR_VISOR_DEFLECTION` | `511..1008` | `8.52–16.80` | Ballistic slow-mo macro (`76→80→56 mm`): `2A (511..738)` outer Nomex peels open (`f=519`) exposing woven golden Kevlar catching supersonic shrapnel (`f=581`) before sealing (`f=732`); `2B (739..1008)` jagged steel shards spark-ricochet off 28 mm visor (`f=767`) & `20°` angled chest plate (`f=860`) | `kevlar_cutaway_open=519`, `kevlar_shrapnel_catch=581`, `kevlar_cutaway_close=732`, `visor_shard_ricochet=767`, `chest_plate_deflect=860` |
| `B3_SUPERSONIC_PRESSURE_WAVE` | `1009..1680` | `16.82–28.00` | **Hero Climax (`44→70 mm`)**: `3A (1009..1239)` ominous buildup (`f=1016`) into **exact `300 ms` `0.00000` BGM silence (`f=1221..1239`)**; `3B (1240..1680)` refractive supersonic overpressure ring (`f=1239`) passes straight through intact suit (`f=1348`) into anatomical X-ray violently squeezing air-filled lungs (`f=1532`) & rupturing eardrums (`f=1621`) | `hidden_threat_swell=1016`, `bgm_silence_start=1221`, `bgm_resume=1239`, `pressure_wave_hit=1239`, `pressure_wave_pass=1348`, `xray_reveal_start=1348`, `lung_squeeze_peak=1532`, `eardrum_rupture_ring=1621`, `xray_fade_out=1676` |
| `B4_SAFE_DISTANCE_PAYOFF` | `1681..1920` | `28.02–32.00` | Sunlit Proving Pad Payoff (`36→38 mm`): hard cut out to wide safe standoff (`f=1681`) as tracked EOD disposal robot advances smoothly on electric servos (`f=1692..1920`) toward blast pedestal while bomb technician operates safely behind standoff blast shield | `robot_standoff_cut=1681`, `robot_servo_roll=1692` |

---

## 3. Canonical World Coordinates & Real EOD-9 Engineering Specs
- **Concrete Desert Proving Pad:** Flat poured blast pad `Z = 0.00 m` (`36 × 36 m`), flanked by desert rock berm & blast walls; camera locked strictly on `-Y` looking `+Y` (180° axis).
- **EOD-9 Bomb Technician (`X = 0.0, Y = 0.0, Z = 0.0`, facing `+X`):** Ensemble mass `80 lbs (36.3 kg)`, standing height `1.84 m`, outer flame-resistant Nomex IIIA shell (`> 1,000 °C` flash protection), `25+` woven para-aramid Kevlar layers (`V50 ~ 1,667 m/s` chest / `600 m/s` limbs), `20°` angled composite chest blast plate (`(0.26, 0.0, 1.31)`) stenciled **`"EOD // GOYAL S MO"`**, `28 mm` laminated polycarbonate-acrylic ballistic visor (`(0.21, 0.0, 1.63)`).
- **Primary Blast Barotrauma Thresholds (Anatomical X-Ray):** Lungs centered `(0.02, ±0.085, 1.32)` (blast lung alveolar squeeze starts `~15–30 psi`, severe `40–70+ psi`); tympanic eardrums at `(0.00, ±0.082, 1.63)` (rupture threshold `~5–15 psi`).
- **Live Explosive Ordnance & Tracked EOD Robot:** Explosive charge on concrete blast pedestal at `(4.20, 0.0, 0.85)` (`4.20 m` standoff test); Beat 4 tracked EOD robot advances along `Y = 0.0` from `X = -3.60 m → +1.85 m` while tech stays behind standoff shield at `(-14.5, -1.15, 0.0)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit concrete desert sky).
- **2K Box-Projected PBR Materials:** `concrete_floor_worn_001` (blast-scarred proving pad), `aerial_rocks_04` (arid desert perimeter berm), `Porcelain003` (angled ceramic armor chest plate), `Metal009` / `Metal046B` (parkerized steel buckles, CNC bezel, shrapnel shards & tracked EOD robot chassis), `Fabric018` (olive-drab Nomex outer shell), `hessian_230` (golden woven Kevlar plies & sandbag burlap), `rusty_metal_02` (live explosive casing).
- **Audio Samples (`audio/samples/`):** `bgm_how_bomb_disposal_suit_works.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(54, 210, 372, 624, 876, 1140, 1554, 1812)`.
