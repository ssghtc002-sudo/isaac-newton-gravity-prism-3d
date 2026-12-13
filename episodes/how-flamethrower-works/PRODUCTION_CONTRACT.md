# PRODUCTION CONTRACT — `how-flamethrower-works` (#09, V19 Native 4K)

- **Episode Slug:** `how-flamethrower-works`
- **Title:** How a Flamethrower Works
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1680` frames (`28.00 s`)
- **Audio Version:** `v1_flamethrower_28s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/flamethrower_contract.py`](src/flamethrower_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode D — Dusk Concrete Proving Range (`2200 K` molten amber-gold burning gel vs cool twilight blue sky & deep charcoal concrete shadows)**. Real 4K twilight `.exr` HDRI (`kloppenheim_06_puresky` / `industrial_sunset_02` graded low twilight exposure) balanced against intense `2200 K` practical flame key light, `2800 K` pyrotechnic muzzle flare sparks, and cool `7500 K` twilight sky rim light across weathered steel tanks and rain-damp concrete bunkers.
2. **Hero Signature Money-Shot:** True-scale **M2A1-7 Twin-Tank Backpack & Wand Flamethrower** (`0.92 m` machined wand barrel along `+X`, central `2,000 PSI` spherical nitrogen tank flanked by twin vertical steel fuel tanks with CNC solid wall-thickness `-Y` cutaway windows) delivering a **4-Stage Continuous-World Climax**:
   - **High-Pressure Nitrogen Push & Zero-Oxygen Sealed Fuel Tank** (inert nitrogen gas pressing down on thick honey-amber thickened gel fuel — zero oxygen, impossible to ignite inside the tanks),
   - **Dense Viscous Gel Rope Surge** (spring-loaded brass poppet valve opens, shooting a cohesive amber liquid rope down the cutaway steel barrel),
   - **Muzzle Pyrotechnic Flare Ignition** (sputtering magnesium-phosphorus flare ignites the exiting gel stream right at the muzzle lip into a `2200 K` roaring liquid-fire jet),
   - **100-ft Wind-Slicing Arc & Concrete Cling Payoff** (heavy burning gel arcs `30.48 m / 100 ft` cleanly through dusk crosswind, splashing onto a reinforced concrete bunker wall where it sticks tight, drips molten beads, and keeps burning).
3. **Exact Director-Approved Verbatim Script (`84 words`, `28.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.08–3.84 s`):** *"When you squeeze a flamethrower's trigger, you aren't actually spraying burning gas."*
   - **B2 (`4.08–11.69 s`):** *"Inside the backpack, pressurized nitrogen pushes down inside twin steel tanks. With zero oxygen, fuel can never burn inside the tanks."*
   - **B3 (`11.90–21.13 s`):** *"Those tanks hold sticky, jelly-like fuel, not thin gasoline. Squeezing the valve shoots a dense rope straight through the barrel. At the muzzle, a blazing flare ignites that rushing stream."*
   - **B4 (`21.30–27.41 s` + `0.59 s` outro):** *"Heavy gel slices through wind, arcing over a hundred feet. When it splashes onto concrete, it sticks tight and keeps burning."*
4. **Orchestral & Real-Foley Sonic Palette:** Dark industrial strings, low cello ostinato, deep contrabass/tuba brass, and thunderous timpani/taiko score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_flamethrower_works.ogg`) with **exact `300 ms` true digital BGM silence (`f = 1092..1110`, peak `0.00000`)** right before the muzzle flare ignition burst; layered real CC0/PD Foley (`pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`) for sharp steel trigger clack, `2,000 PSI` nitrogen hiss, viscous hydraulic liquid surge, sputtering pyrotechnic flare pop, massive roaring liquid-fire whoosh cutting twilight wind, and heavy wet fiery concrete splash & sizzling crackle.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through CNC solid wall-thickness twin-tank & barrel cutaways, mechanical pressure gauge needle, translucent honey-amber viscous gel stream, white-hot flare sparks, and AgX amber-gold flame plumes. Official channel mark **`"GOYAL S MO M2"`** physically stenciled/riveted onto the `-Y` face of the near twin steel fuel tank at `(-0.620, -0.264, 1.485)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1680` @ `60 fps`, `28.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TRIGGER_HOOK` | `1..245` | `0.00–4.08` | Mode D Dusk Macro (`52→42 mm`): gloved hand squeezes M2 steel wand trigger (`f=23..87`), brass valve snaps, camera glides back along reinforced hose to twin steel backpack tanks displaying `"GOYAL S MO M2"` | `trigger_squeeze=23`, `valve_clack=87`, `gas_myth_reveal=163` |
| `B2_NITROGEN_ZERO_O2` | `246..714` | `4.10–11.90` | Twin-tank CNC cutaway (`48→54 mm`): central `2,000 PSI` nitrogen sphere opens (`f=348`), brass pressure gauge spikes (`f=377`), pressurized N₂ gas presses down onto sealed fuel columns (`f=462`) proving zero oxygen can burn inside the steel tanks (`f=588`) | `nitrogen_valve_open=348`, `gauge_spike=377`, `nitrogen_push_peak=462`, `zero_o2_seal=588` |
| `B3_GEL_VALVE_MUZZLE` | `715..1278` | `11.92–21.30` | **Cutaway Gel → Barrel Surge → Muzzle Ignition (`54→46→44 mm`)**: sticky honey-amber napalm gel sloshes inside cutaway tank (`f=762`), brass barrel valve opens (`f=960`), dense liquid gel rope rockets down barrel (`f=975..1092`) → **exact `300 ms` BGM silence (`f=1092..1110`)** → pyrotechnic flare pops (`f=1110`) igniting roaring `2200 K` liquid fire stream (`f=1127`) | `gel_reveal=762`, `valve_open=960`, `gel_surge_start=975`, `bgm_silence_start=1092`, `bgm_resume=1110`, `flare_pop=1110`, `muzzle_ignite=1127` |
| `B4_ARC_CONCRETE_PAYOFF` | `1279..1680` | `21.32–28.00` | **100-ft Wind-Slicing Arc → Concrete Splash Payoff (`38→48 mm`)**: twilight crane tracks cohesive burning gel rope slicing dusk wind over `100 ft / 30.48 m` (`f=1310..1470`), slamming onto reinforced concrete bunker wall (`f=1474`), sticking tight (`f=1562`) and dripping molten amber-gold fire through `f=1680` | `wind_slice_start=1310`, `arc_apex=1380`, `concrete_splash=1474`, `gel_cling_burn=1562`, `outro_sizzle=1644` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (M2A1-7)
- **Downrange Firing Axis:** `+X` (`Y = 0.0`, concrete range floor `Z = 0.0 m`); camera views cutaway backpack, wand, and fire arc from `-Y` looking `+Y`.
- **Backpack Assembly (`X = -0.62 m`):** Central `2,000 PSI` nitrogen sphere at `(-0.62, 0.00, 1.38)` (`R = 0.115 m`); twin vertical steel fuel tanks (`R = 0.088 m`, `H = 0.56 m`) at `(-0.62, ±0.175, 1.35)`; CNC cutaway on `-Y` near tank; brand stencil **`"GOYAL S MO M2"`** at `(-0.620, -0.264, 1.485)`.
- **Wand & Muzzle (`Z = 1.26 m`):** Reinforced rubber hose `(-0.62, -0.14, 1.04) → (0.00, -0.02, 1.26)`; trigger & brass valve housing `X = 0.06..0.24 m`; cutaway steel barrel `X = 0.24..0.92 m` (`ID = 24 mm`, `OD = 36 mm`); pyrotechnic flare igniter head at `(0.925, 0.00, 1.295)`.
- **Concrete Proving Range & Target Wall:** Concrete apron `X = -6.0..42.0 m`, `Z = 0.0 m`; Jersey barriers along `Y = ±4.5 m`; reinforced concrete bunker target wall at **`X = 31.40 m`** (exact `100 ft = 30.48 m` from muzzle `X = 0.92 m`), fiery gel splash impact center at `(31.40, 0.00, 1.45)`.

---

## 4. Verified Staged Real 3D Assets, PBR & QA Hero Frames
- **Staged Real `.glb` Assets (`episodes/how-flamethrower-works/assets/`):** `flamethrower_backpack_real.glb`, `flamethrower_wand_real.glb`, `pressure_tanks_twin_real.glb`, `gas_cylinder_heavy_real.glb`, `pressure_regulator_valve_real.glb`, `pressure_gauge_real.glb`, `brass_torch_nozzle_real.glb`, `propane_torch_nozzle_real.glb`, `concrete_bunker_wall_real.glb`, `concrete_barrier_real.glb`.
- **32-bit `.exr` HDRI & 2K PBR:** `kloppenheim_06_puresky` (twilight graded) / `industrial_sunset_02`; `metal_plate` (weathered gunmetal & twin tanks), `painted_metal_shutter` (olive drab military tank enamel), `rusty_metal_02` (heat-scorched muzzle shroud), `aerial_rocks_04` / concrete PBR (weathered proving-range apron & target wall).
- **Audio Samples (`audio/samples/`):** `bgm_how_flamethrower_works.ogg`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`.
- **QA Hero Frames (`8`):** `(72, 210, 420, 620, 840, 1040, 1170, 1520)`.
