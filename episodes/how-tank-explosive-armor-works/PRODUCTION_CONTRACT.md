# PRODUCTION CONTRACT — `how-tank-explosive-armor-works` (S2-24, V19 Native 4K)

- **Episode Slug:** `how-tank-explosive-armor-works`
- **Title:** How Tank Explosive Armor Stops Rockets (Kontakt-5 / ERA Explosive Reactive Armor)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1800` frames (`30.00 s`)
- **Audio Version:** `v1_era_armor_30s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/era_contract.py`](src/era_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).
- **Verified Science:** Explosive Reactive Armor (ERA, e.g., Kontakt-1 / Kontakt-5) counters shaped-charge RPGs by bolting angled steel boxes filled with a thin plasticized explosive sheet (`~5.4 mm` PVV-5A) sandwiched between **two flat `~2.3 mm` steel flyer plates** onto the tank's exterior armor at `~60°` obliquity. When a solid **Mach-25 (`> 8,500 m/s`) hypervelocity copper shaped-charge spear** pierces the outer steel plate, it detonates the hidden explosive layer; the blast accelerates **both angled steel flyer plates** outward and sideways across the incoming jet's path at `~1 km/s`, continuously feeding fresh moving steel across the copper spear to shear, chop, and destabilize it so scattered fragments splatter harmlessly off the thick main tank hull underneath.

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Arid Armored Proving Ground** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.8°` high desert sun shadows across sculpted `128×128` arid rocky berm terrain, concrete range apron, and heavy desert-olive/tan main battle tank sloped glacis & turret armor). All internal ERA sandwich cutaways happen **in-place inside the same sunlit desert proving range** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **`60°`-angled Kontakt-5 / ERA Reactive Armor Brick Array** bolted onto thick `120 mm` rolled homogeneous armor (RHA) tank hull, hero center brick stenciled in matte tactical off-white **`"ERA // GOYAL S MO"`**, revealing the full four-stage counter-jet shear physics:
   - **Beat 1 — Incoming RPG-7 & Mach-25 Solid Copper Spear vs Ordinary Steel:** Ultra-slow-mo macro (`85mm f/1.8`) on an incoming anti-tank rocket (`f=20`) striking armor (`f=55`) and firing a gleaming **solid** Mach-25 copper shaped-charge spear (`f=101`) streaking toward angled ERA bricks, contrasted with a side cutaway showing the razor-thin copper jet punching clean through ordinary RHA steel (`f=326`).
   - **Beat 2 — Angled ERA Bricks & Steel-Explosive-Steel Sandwich Cutaway:** Camera sweeps onto angled olive-green ERA bricks bolted onto the desert tank's outer hull (`f=513`); crisp solid beveled cross-section opens in-place (`f=691`) exposing the thin white explosive sheet cleanly sandwiched between two flat `~2.3 mm` angled steel flyer plates (`f=796`) mounted at `60°` over the thick main hull.
   - **Beat 3 — Outer Plate Pierce, ERA Counter-Detonation & Sideways Flyer-Plate Chop:** Incoming copper spear slices through the outer steel plate (`f=951`) into **exact `300 ms` (`18f`) `0.00000` digital BGM silence (`f=981..999`, `16.350..16.650 s`)**; the hidden explosive layer detonates outward in a blinding AgX molten amber-gold flash (`f=999`), hurling **BOTH** angled steel flyer plates sideways across the incoming jet's path (`f=1108`) and continuously shearing & feeding fresh moving steel into the copper spear (`f=1384`) to chop it into tumbling scattered droplets; cutaway seals 100% (`f=1518`).
   - **Beat 4 — Harmless Fragment Splatter & Intact Main Tank Hull Payoff:** Shredded, dispersed copper droplets splash harmlessly in bright sparks off the thick intact main hull armor underneath (`f=1586`); wide proving-ground pull-back clears dust and smoke (`f=1689`) to reveal the desert tank turret completely intact.
3. **Exact Director-Approved Verbatim Script (`89 words`, `30.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +10%`, `atempo = 1.000`):**
   - **S1 (`0.06–4.36 s`):** *"An RPG hits a tank and fires a solid copper spear past Mach twenty-five."*
   - **S2 (`4.46–7.87 s`):** *"That razor-thin jet punches straight through ordinary steel tank armor."*
   - **S3 (`7.98–11.40 s`):** *"So tanks bolt angled explosive bricks right onto their outside hull."*
   - **S4 (`11.50–14.88 s`):** *"Each brick sandwiches thin explosive between two flat steel plates."*
   - **S5 (`15.00–17.88 s`):** *"When the copper spear pierces in, it detonates that hidden charge."*
   - **S6 (`17.98–21.67 s`):** *"The blast hurls both angled plates sliding sideways across the jet's path."*
   - **S7 (`21.78–25.31 s`):** *"Moving steel continuously chops the copper spear into scattered pieces."*
   - **S8 (`25.42–28.94 s` + `1.06 s` clean intact tank finale):** *"Those broken fragments splatter harmlessly off the thick main hull underneath."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **D-Minor / A-Phrygian Heavy Armored Warfare Orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_era.ogg`) featuring Contrabass, driving Cello ostinato, Staccato Strings, French Horns, Low Brass/Tuba, Heavy Trombones, Choir Aahs, Timpani, Taiko, and Military Snare with **exact `300 ms` `0.00000` digital BGM silence (`f=981..999`, `16.350..16.650 s`)** right before ERA counter-detonation; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) locked `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely via machined solid beveled cutaways, gleaming Mach-25 solid copper spear geometry, opposite angled steel flyer plates shearing across the jet, and harmless spark ricochets off thick RHA steel. Official channel mark **`"ERA // GOYAL S MO"`** physically stenciled in matte tactical white on the angled hero ERA brick (`BRAND_LOCAL_OFFSET = (0.000, -0.0657, 0.036)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `> 1.05 s` early on the intact tank payoff.

---

## 2. 4-Beat Cinematic Architecture (`1..1800` @ `60 fps`, `30.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_RPG_COPPER_SPEAR_HOOK` | `1..478` | `0.00–7.97` | Mode C Sunlit Arid Proving Ground (`60→62→56→58 mm`): `1A-1B (1..268)` macro Mute Test on RPG rocket (`f=20`), piezo strike (`f=55`), and solid Mach-25 copper spear (`f=101`) streaking toward angled `"ERA // GOYAL S MO"` brick; `1C (269..478)` razor-thin copper jet slices straight through ordinary RHA steel (`f=326`) | `rpg_incoming_whine=20`, `rpg_nose_strike=55`, `copper_spear_fire=101`, `ordinary_armor_pierce=326` |
| `B2_ERA_SANDWICH_CUTAWAY` | `479..900` | `7.98–15.00` | Angled ERA Array & Sandwich Cutaway (`50→54→72 mm`): `2A (479..688)` angled olive-green ERA bricks bolted across sloped desert tank hull (`f=513`); `2B (689..900)` in-place solid beveled cutaway opens (`f=691`) exposing white explosive sheet between two flat `~2.3 mm` steel flyer plates at `60°` (`f=796`) | `era_bricks_reveal=513`, `cutaway_open=691`, `sandwich_layers_pulse=796` |
| `B3_ERA_BLAST_FLYER_CHOP` | `901..1524` | `15.02–25.40` | Counter-Explosion & Sideways Shear (`60→58→56 mm`): `3A (901..1078)` copper spear pierces outer plate (`f=951`) -> **exact `300 ms` `0.00000` BGM silence (`f=981..999`)** -> ERA counter-blast flashes amber-gold (`f=999`); `3B (1079..1306)` BOTH angled steel plates hurl sideways across jet path (`f=1108`); `3C (1307..1524)` moving steel continuously chops spear into tumbling droplets (`f=1384`), cutaway seals (`f=1518`) | `outer_plate_pierce=951`, `bgm_silence_start=981`, `bgm_resume=999`, `era_detonate=999`, `flyer_plates_launch=1108`, `copper_jet_chop=1384`, `cutaway_close=1518` |
| `B4_INTACT_MAIN_HULL_PAYOFF` | `1525..1800` | `25.42–30.00` | **Intact Main Hull Payoff (`42→40→38 mm`)**: `4A (1525..1680)` shredded copper droplets splatter harmlessly in sparks off thick intact main armor (`f=1586`); `4B (1681..1800)` wide sunlit proving-ground pull-back as smoke clears revealing completely intact desert tank turret (`f=1689`) | `hull_fragment_splatter=1586`, `intact_hull_reveal=1689` |

---

## 3. Canonical World Coordinates & Verified Armor Physics
- **Sunlit Arid Armored Proving Ground:** Ground `Z = 0.00 m`, sculpted `128×128` arid desert rocky berm rising behind `Y = +16..+55 m`, concrete range apron underfoot; camera strictly on `-Y` looking `+Y` (180° axis).
- **Main Battle Tank Glacis / Turret Armor (`TANK_HULL_CENTER = (0.360, 0.140, 1.350)`):** Thick `120 mm` rolled homogeneous armor face at `MAIN_HULL_FACE_X = 0.185 m` sloped at `60°` obliquity.
- **Hero Kontakt-5 / ERA Reactive Armor Brick (`ERA_BRICK_CENTER = (0.000, 0.000, 1.350)`):** `252 × 130 × 54 mm` angled `60°` box housing two `~2.3 mm` (`4.0 mm` cutaway wall) flat steel flyer plates sandwiching a `5.4 mm` (`10.0 mm` cutaway) white explosive sheet; physically stenciled **`"ERA // GOYAL S MO"`** at local `(0.000, -0.0657, 0.036)`.
- **Incoming RPG-7 & Mach-25 Copper Spear:** Travels horizontally `-X → +X` along `JET_AXIS_Z = 1.350 m` (`JET_START_X = -1.450 m` → `JET_IMPACT_X = -0.022 m`); counter-blast drives outer/inner flyer plates along brick normal `(-0.866, 0, +0.500)` and `(+0.866, 0, -0.500)` at `~1 km/s`, continuously feeding fresh steel sideways across the jet axis.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit arid proving ground sky).
- **2K Box-Projected PBR Materials:** `aerial_rocks_04` (arid desert proving terrain), `Metal009` / `Metal049A` / `Metal032` (RHA steel hull, flyer plates, CNC bevels, hex bolts), `green_metal_rust` / `PaintedMetal006` (olive ERA bricks), `Metal047A` (burnished pure copper jet), `hessian_230` (burlap sandbags), `cracked_concrete_wall` / `concrete_floor_worn_001` (range concrete pad & barriers).
- **Audio Samples (`audio/samples/`):** `bgm_era.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(54, 360, 560, 780, 1008, 1188, 1410, 1710)`.
