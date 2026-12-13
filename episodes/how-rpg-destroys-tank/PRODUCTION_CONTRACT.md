# PRODUCTION CONTRACT — `how-rpg-destroys-tank` (V19 Native 4K)

- **Episode Slug:** `how-rpg-destroys-tank`
- **Title:** How a Rocket Launcher RPG Destroys a Tank (#04)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1920` frames (`32.00 s`)
- **Audio Version:** `v1_rpg_tank_32s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/2.8–6.4`, `use_motion_blur = True`).
- **SSOT:** [`src/rpg_contract.py`](src/rpg_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Dusty Armored Proving Ground Daylight** (`kloppenheim_06_puresky` 4K 32-bit `.exr` HDRI driving weathered olive-drab steel, oiled copper liner, rolled homogeneous armor steel, and dry proving-ground dust; crisp `0.9°` arid sun shadows vs warm `2800K` rocket-plume & shaped-charge practical lights; ZERO muddy grey `Principled Volume` haze blobs).
2. **Hero Signature Money-Shot:** Real-proportion RPG-7 launcher (`0.95 m` olive-drab steel tube with laminated birch heat shield & `"GOYAL S MO RPG-7"` flank stencil) firing an `85 mm` PG-7V HEAT warhead across a single continuous dusty proving ground straight into thick `260 mm` Rolled Homogeneous Armor (RHA) tank steel. After a **seamless bullet-time solid CNC cutaway** reveals the piezoelectric nose crystal crushing, the electric jolt shooting back to the tail detonator, and the RDX blast inverting the hollow copper cone inside-out into a **Mach-25 solid copper spear**, the Money-Shot showcases **hydrodynamic armor penetration**: without melting the tank, crushing kinetic pressure (`>100 GPa`, `100×` steel yield strength) causes solid steel armor to petal and **splash radially apart like liquid** while the solid copper spear punches straight into the tank interior.
3. **Exact Director-Approved Verbatim Script (`92 words`, `32.00 s`, ZERO meta-intros):**
   - **B1 (`0.08–6.92 s`):** *"When an RPG fires, a small booster kicks the rocket out safely. Tail fins snap open immediately as it clears the tube."*
   - **B2 (`7.20–11.27 s`):** *"Ten meters out, the main rocket motor finally ignites—saving the shooter's face."*
   - **B3 (`11.60–23.02 s`):** *"The instant its nose hits steel, a tiny pressure crystal crushes inside. It shoots an electric jolt straight back to the tail detonator. The blast turns a hollow copper cone inside-out into a Mach twenty-five spear."*
   - **B4 (`23.50–31.38 s`):** *"Shockingly, this solid copper spear never even melts the tank. Under crushing kinetic pressure, solid steel armor simply splashes apart like liquid."*
4. **Orchestral & Real-Foley Sonic Palette:** Dark-tension D-minor contrabass/cello pulse + heavy brass swell (`FluidSynth` + `FluidR3_GM.sf2` cached to `audio/samples/bgm_how_rpg_destroys_tank.ogg`) with **exact `300 ms` true digital BGM silence (`peak = 0.00000`, `f = 1392..1410`)** right before the climax twist; layered real CC0/PD Foley (`cc0_howling_wind`, `pd_gunshot_a/b`, `pd_explosion_blast/heavy`, `cc0_sub_braam`, `pd_water_plunge`) synced `±1f` to `EV`: muffled booster thump, sharp metallic fin snap, roaring 10m sustainer ignition, piezo crystal crack + high-voltage electric zip, deep RDX detonation boom, Mach-25 copper spear metallic shriek, and visceral liquid-steel hydrodynamic armor splash.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown strictly through solid CNC warhead cutaway, glowing piezo-to-tail electric circuit pulse, AgX amber-gold RDX shockwave, copper cone inversion, and hydrodynamic steel splash. Official channel mark **`"GOYAL S MO RPG-7"`** physically stenciled on the camera-facing (`-Y`) launcher tube at `(-0.220, -0.024, +0.004)` (zero 2D watermark).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `NDC Y = -0.562` (`Y = 1470–1540 px`).

---

## 2. Continuous 4-Beat One-Take Architecture (`1..1920` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_BOOSTER_LAUNCH` | `1..432` | `0.00–7.20` | Tight 3/4 RPG-7 muzzle & `"GOYAL S MO RPG-7"` stencil macro (`48→44 mm`): trigger pull (`f=42`), small booster kicks PG-7V safely out tube (`f=61`) with rear backblast puff; camera glides right as rocket clears muzzle (`f=216`) and 4 curved steel tail fins snap open `0°→90°` (`f=282..308`) | `trigger_pull`, `booster_fire`, `tube_exit`, `fin_snap`, `fin_lock` |
| `B2_SUSTAINER_IGNITE` | `433..696` | `7.22–11.60` | Dynamic side-tracking chase (`38→36 mm`): rocket coasts to `10.0 m` safe standoff (`f=456`), 6 canted sustainer nozzles ignite in roaring amber-gold plume (`f=569`) accelerating straight toward tank RHA glacis (`X = 16.0 m`) | `ten_meter_mark`, `sustainer_ignite`, `sustainer_boost_peak` |
| `B3_PIEZO_MUNROE` | `697..1410` | `11.62–23.50` | Bullet-time freeze + macro CNC cutaway (`58→66 mm`): nose probe hits steel (`f=752`), piezo crystal crushes (`f=866`), cyan-violet electric jolt shoots straight back (`f=984`) to tail detonator (`f=1082`), RDX blast (`f=1138`) turns hollow copper cone inside-out (`f=1236`) into Mach-25 solid copper spear (`f=1326`) | `nose_impact`, `piezo_crush`, `electric_jolt`, `tail_detonator`, `he_detonation`, `copper_cone_collapse`, `spear_formation` |
| `B4_HYDRODYNAMIC_SPLASH` | `1411..1920` | `23.52–32.00` | **Hero Money-Shot (`52→42 mm`)**: `300 ms` true digital BGM silence (`f=1392..1410`), solid crystalline Mach-25 copper spear punches into `260 mm` RHA tank steel (`f=1460`); under crushing kinetic pressure, solid armor steel splashes radially apart like liquid (`f=1794`) and bursts into interior spall (`f=1850`) | `bgm_silence_start`, `bgm_resume`, `spear_strike_armor`, `hydro_splash_peak`, `armor_breach_exit` |

---

## 3. Canonical World Coordinates & Real-World Engineering Dimensions
- **Coordinate Frame:** Proving ground flight axis along `+X` (`Y = 0, Z = 0`); camera operates on `-Y` looking `+Y` toward the cutaway side.
- **RPG-7 Launcher:** Rear Venturi cone `X = -0.950 m`, trigger/pistol grip `X = -0.380 m`, tube muzzle `X = 0.000 m`, bore diameter `40 mm`, channel stencil `"GOYAL S MO RPG-7"` at `(-0.220, -0.024, +0.004)`.
- **PG-7V Warhead (`85 mm`):** Total length `0.925 m`, nose piezo fuze probe tip `0.000 m` (local), hollow copper liner cone (`42°` apex, `76 mm` base Ø, `2.2 mm` wall) at `-0.180..-0.285 m` behind nose tip, RDX/OKFOL explosive fill `-0.200..-0.355 m`, PIBD tail detonator at `-0.355 m`, 6 canted sustainer nozzles at `-0.470 m`, 4 spring-loaded stabilizing fins at `-0.870 m`.
- **10-Meter Standoff & Tank Armor Target:** Sustainer ignition at `X = 10.000 m`; heavy RHA tank glacis cutaway plate from `X = 16.000 m` (outer face) to `X = 16.260 m` (`260 mm` thick solid rolled armor steel).

---

## 4. Verified Asset Plan, Audio Mastering & QA Targets
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (`4k`, Mode C arid proving ground).
- **2K/4K PBR Materials (`src/cc0_assets.py`):** `metal_plate` (RHA tank armor & RPG launcher tube), `wood_plank_wall` (RPG-7 laminated heat shield), `aerial_rocks_04` (dusty proving ground terrain), `rusty_metal_02` (weathered tank hull details).
- **Real CC0/PD Audio Cache (`audio/samples/`):** `bgm_how_rpg_destroys_tank.ogg`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_water_plunge.wav`.
- **Broadcast Mastering Spec:** `48 kHz` stereo, `-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`, exact `0.00000` digital BGM silence (`300 ms`), `rate <= +14%`, `atempo <= 1.06`.
- **QA Hero Frames (`10`):** `(64, 290, 576, 756, 872, 1018, 1148, 1296, 1510, 1810)`.
