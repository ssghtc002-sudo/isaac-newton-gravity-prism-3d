# PRODUCTION CONTRACT — `how-bunker-buster-bomb-works` (S2-23, V19 Native 4K)

- **Episode Slug:** `how-bunker-buster-bomb-works`
- **Title:** How a Bunker Buster Bomb Punches Underground
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2040` frames (`34.00 s`)
- **Audio Version:** `v1_bunker_buster_34s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/bunker_contract.py`](src/bunker_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C (Sunlit Rocky Mountain Desert) -> Mode D (Subterranean Geological Cutaway)** in ONE continuous 3D world (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.8°` desert sun over rocky mesas & exposed concrete bunker cap, descending seamlessly down the sliced `-Y` geological cross-section into cool tungsten/fluorescent underground bunker decks and the sealed subterranean command vault — ZERO void teleports!).
2. **Hero Signature Money-Shot:** True-scale **GBU-28 Hardened Nickel-Cobalt Steel Deep-Earth Penetrator (`3.88 m` length, `14.5 in / 0.368 m` diameter, foot-thick `0.38 m` solid forged steel alloy nose cone, `2.5 in` side walls, physical casing stencil `"GBU-28 // GOYAL S MO"`)** contrasted against a thin-skin surface bomb:
   - **Beat 1 (`0.00–6.90 s`):** Thin-skin normal bomb explodes harmlessly on the reinforced bunker roof leaving only surface scorch marks; immediately followed by the matte-grey GBU-28 screaming vertically downward at Mach 1+ while a smooth solid CNC cutaway reveals its ultra-thick forged hardened nickel-cobalt steel alloy casing.
   - **Beat 2 (`6.92–10.80 s`):** Foot-thick solid forged steel nose punches cleanly straight through `20+ feet` of densely rebar-reinforced concrete roof slab and stratified granite bedrock without shattering, snapping steel rebar bars and spraying concrete rubble.
   - **Beat 3 (`10.82–26.00 s`):** Hardened Tail Void-Sensing Fuze (**HTVSF**) smart accelerometer microchip tracks `> 8,000 G` deceleration spikes in solid concrete and sudden near-zero drops in hollow open air — pulsing green and counting each empty underground deck (**Floor 1 -> Floor 2 -> Floor 3**) as it waits for the deepest command vault.
   - **Beat 4 (`26.02–34.00 s`):** Tail computer flashes amber to trigger the warhead, casing seals 100%, **exact `300 ms` `0.00000` digital BGM silence (`f = 1632..1650`, `27.200–27.500 s`)**, then the delayed buried detonation erupts inside the sealed command vault — blinding AgX amber-gold pressure waves rebound violently off thick concrete walls, buckling structural columns and collapsing the entire underground fortress from within!
3. **Exact Director-Approved Verbatim Script (`100 words exact`, `34.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +10%`, `atempo = 1.000`):**
   - *"Drop a normal bomb on an underground bunker, and it explodes on the roof. Instead, this bomb wears a thick casing of hardened steel alloy. That heavy nose punches straight through dozens of feet of concrete without breaking. Inside the tail sits a smart fuse measuring every shockwave. When concrete gives way to open air, deceleration suddenly drops. The tiny computer counts each empty floor it smashes straight through. Floor one. Floor two. Floor three. Waiting until the deepest command vault, it finally triggers the warhead. Trapped underground, the shockwave bounces off concrete walls, collapsing the entire fortress from within."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **C-Minor / G-Phrygian subterranean seismic orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached portably to `audio/samples/bgm_bunker.ogg`) featuring Contrabass, driving Cello ostinato, Tremolo Strings, French Horns, Low Brass/Trombones, Choir swells, Timpani, and Taiko with **exact `300 ms` true digital BGM silence (`f = 1632..1650`, `27.200–27.500 s`, peak `0.00000`)** right before the subterranean vault detonation; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) synced `±0..1f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC machined steel-casing cutaways, rebar-laced concrete strata, glowing tail accelerometer pulses (green void counts -> amber trigger), and trapped pressure-wave reflections. Official channel mark **`"GBU-28 // GOYAL S MO"`** physically stenciled in matte tactical off-white on the bomb casing (`BRAND_LOCAL_OFFSET = (0.0, -0.186, 1.55)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `> 1.2 s` early on the final collapse rumble.

---

## 2. 4-Beat Cinematic Architecture (`1..2040` @ `60 fps`, `34.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SURFACE_DUD_AND_STEEL_CASING` | `1..414` | `0.00–6.90` | Mode C Rocky Mountain Desert (`52→82 mm`): `1A (1..210)` normal thin-skin bomb falls (`f=4`) & scorches bunker roof (`f=138`); `1B (211..414)` GBU-28 (`"GBU-28 // GOYAL S MO"`) dives vertically (`f=214`) as CNC casing cutaway opens (`f=290`) revealing forged steel alloy walls | `normal_bomb_whistle=4`, `normal_roof_explode=138`, `gbu28_dive_start=214`, `casing_cutaway_open=290` |
| `B2_CONCRETE_REBAR_PENETRATION` | `415..648` | `6.92–10.80` | Forged Steel Nose Cutaway (`72→74 mm`): foot-thick solid forged nose cone punches straight through `20+ ft` of rebar-reinforced concrete (`f=455`) & stratified bedrock (`f=555`), snapping steel rebar without fracturing | `concrete_impact=455`, `rebar_snap_crunch=555` |
| `B3_SMART_TAIL_FUZE_VOID_COUNT` | `649..1560` | `10.82–26.00` | Subterranean Cross-Section (`92→48→54 mm`): `3A (649..846)` tail smart accelerometer microchip (`f=654`) reads shockwave G-loads (`f=797`); `3B (847..1068)` concrete breaks to open air (`f=924`) & deceleration drops (`f=1029`); `3C (1069..1560)` microchip pulses green counting **Floor 1 (`f=1296`) -> Floor 2 (`f=1350`) -> Floor 3 (`f=1408`)** down to deep command vault | `tail_fuze_zoom=654`, `shockwave_measure=797`, `open_air_drop=924`, `decel_drop_beep=1029`, `floor_1_ping=1296`, `floor_2_ping=1350`, `floor_3_ping=1408` |
| `B4_DEEP_VAULT_DETONATION_COLLAPSE` | `1561..2040` | `26.02–34.00` | **Hero Climax (`78→35 mm`)**: `4A (1561..1649)` tail computer flashes amber (`f=1574`), cutaway seals 100%, **exact `300 ms` `0.00000` BGM silence (`f=1632..1650`)**; `4B (1650..2040)` buried vault detonation (`f=1650`), AgX pressure waves bounce violently off concrete walls (`f=1752`), collapsing entire underground fortress from within (`f=1844..2040`) | `fuze_amber_arm=1574`, `bgm_silence_start=1632`, `bgm_resume=1650`, `vault_detonation=1650`, `wall_shock_bounce=1752`, `bunker_collapse=1844` |

---

## 3. Canonical World Coordinates & Verified Engineering Specs
- **Surface Desert & Bunker Roof (`Z = 0.00 .. -6.10 m`):** Sculpted rocky mountain desert plateau (`Z = 0.00 m`), exposed concrete blast apron (`Z = +0.15 m`), `14 ft` (`4.2 m`) steel-rebar concrete slab (`Z = 0.00 .. -4.20 m`), `6 ft` (`1.9 m`) stratified granite bedrock overburden (`Z = -4.20 .. -6.10 m`).
- **3-Floor Subterranean Cross-Section (`Y = -0.60 m` clean geological cutaway plane):**
  - **Floor 1:** Open air `Z = -6.10 .. -9.10 m`, `1.0 m` reinforced concrete slab `Z = -9.10 .. -10.10 m`.
  - **Floor 2:** Open air `Z = -10.10 .. -13.10 m`, `1.0 m` reinforced concrete slab `Z = -13.10 .. -14.10 m`.
  - **Floor 3 (Deepest Sealed Command Vault):** Open air `Z = -14.10 .. -18.50 m` (`X = -5.5 .. +5.5 m`), blast columns at `X = ±3.8 m`, detonation center `(0.0, 0.0, -16.40)`.
- **GBU-28 / MOP Penetrator Lineage:** Forged high-strength nickel-cobalt steel alloy casing (`3.88 m` length, `0.368 m` dia, `0.38 m` solid forged nose cone, `0.065 m` side walls), Hardened Tail Void-Sensing Fuze (`HTVSF`) at `Z_local = 3.35 m`, physical stencil `"GBU-28 // GOYAL S MO"` at `(0.0, -0.186, 1.55)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit rocky mountain desert sky).
- **2K Box-Projected PBR Materials:** `aerial_rocks_04` (desert plateau & mesas), `concrete_floor_worn_001` + `concrete_layers_02` + `cracked_concrete_wall` + `concrete_wall_006` + `Concrete031`/`033`/`036`/`044D` (reinforced bunker roof, rebar-slab cutaway & subterranean vaults), `Metal009` + `Metal046B` + `Metal038` + `PaintedMetal006` (forged nickel-cobalt GBU-28 casing, bright CNC cutaway steel, `#11` steel rebar & Mk-82 olive bomb), `rock_face_03` + `Rock051` + `dark_rock` + `Rock030` (stratified geological granite bedrock cross-section).
- **Audio Samples (`audio/samples/`):** `bgm_bunker.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(148, 318, 520, 740, 960, 1360, 1605, 1850)`.
