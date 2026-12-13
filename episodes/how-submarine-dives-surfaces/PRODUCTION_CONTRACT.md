# PRODUCTION CONTRACT — `how-submarine-dives-surfaces` (#15, V19 Native 4K)

- **Episode Slug:** `how-submarine-dives-surfaces`
- **Title:** How a Submarine Dives & Surfaces
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1980` frames (`33.00 s`)
- **Audio Version:** `v1_submarine_dives_surfaces_33s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/sub_contract.py`](src/sub_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C → Mode D Continuous Waterline-to-Abyss Transition** — opens in crisp sunlit North Atlantic maritime daylight (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI, `0.9°` sun disc glinting off sculpted ocean swell and dark anechoic-tile hull), transitions smoothly beneath the surface through volumetric refracted daylight caustics into deep abyssal indigo (`sRGB (4, 14, 30)`), accented by warm amber interior ballast-bay work lights (`2800 K`), crisp `4,500 PSI` golden-brass air flasks, and dazzling sunlit whitewater foam during the final emergency breach.
2. **Hero Signature Money-Shot:** Real-scale **`GOYAL S MO SSN-01` Nuclear Attack Submarine (`110.0 m` length, `10.4 m` beam, `7.2 m` conning tower)** executing the complete real-world naval **Archimedes Buoyancy & Emergency Main Ballast Tank (MBT) Blow** cycle inside one continuous ocean world:
   - **Surface Positive Buoyancy & CNC Ballast Cutaway** (starboard outer hull opens smoothly to reveal dry annular Main Ballast Tanks packed with buoyant air),
   - **Top Hydraulic Vent Eruption & Bottom-Grate Seawater Flood** (wide dorsal hydraulic vent louvers swing open -> trapped air erupts upward in frothy white surface plumes -> dense seawater surges upward through permanently open keel flood grates, flooding the MBT to `96%`),
   - **Submergence & Forward Diving-Plane Pitch-Down** (cutaway seals cleanly, flooded hull slips beneath sunlit waves, forward bow/sail hydroplanes tilt `-22°` to steer the nose into the dark indigo abyss),
   - **4,500 PSI Air-Flask Blow & Monumental Surface Breach** (top vents slam shut -> **exact `300 ms` `0.00000` BGM silence** -> `4,500 PSI` high-pressure air flasks blast seawater violently back out the bottom grates -> cutaway seals 100% -> positively buoyant submarine rockets `+34°` straight upward, bursting skyward through the ocean surface in a towering sunlit whitewater breach plume).
3. **Exact Director-Approved Verbatim Script (`100 words`, `33.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +0%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.93 s`):** *"Floating on the surface, a submarine keeps giant outer ballast tanks packed with air. That air makes the whole sub lighter than the water around it."*
   - **B2 (`7.20–16.56 s`):** *"To dive, the crew opens wide vents along the top of the tanks. Trapped air erupts upward in foamy white sprays. Meanwhile, heavy seawater floods up through open grates underneath."*
   - **B3 (`16.82–24.38 s`):** *"Soon, the flooded sub loses buoyancy and slips beneath the waves. Forward diving planes then tilt the nose downward into the dark ocean."*
   - **B4 (`24.72–32.21 s` + `0.79 s` breach splash outro):** *"To surface, top vents slam shut and high-pressure air blasts water back out. Instantly buoyant again, the submarine rockets straight upward."*
4. **Orchestral & Real-Foley Sonic Palette:** Deep oceanic **D-minor → D-major heroic breach** score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_submarine_dives_surfaces.ogg`) featuring Contrabass, Cello ostinato, Tremolo Strings, Soaring Violins, French Horns, Brass Section, Tuba, Timpani, and Taiko with **exact `300 ms` true digital BGM silence (`f = 1635..1653`, `27.25–27.55 s`, peak `0.00000`)** right before the `4,500 PSI` air-blow blast; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b.wav`, `cc0_sub_braam.wav`) for ocean waves bed, submarine diving klaxon & sonar pings, hydraulic vent actuator clank, roaring foamy air eruption, rushing seawater ballast flood, hydraulic diving-plane groan, metallic vent slam, `4,500 PSI` compressed air blow roar, and colossal ocean breach splashdown.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely via solid CNC wall-thickness ballast tank cutaway, animated dorsal vent louvers, rising waterline fill mesh, ventral grate flood jets, articulated forward diving planes, and golden `4,500 PSI` high-pressure air flasks. Official channel mark **`"GOYAL S MO SSN-01"`** physically stenciled in crisp naval tactical white on the flat upper starboard conning tower (`local (+15.80, -1.734, +10.35)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1980` @ `60 fps`, `33.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SURFACE_BALLAST_AIR` | `1..432` | `0.00–7.20` | Mode C sunlit waterline tracking (`26→24.5 mm`): `GOYAL S MO SSN-01` rides buoyant on open ocean swell (`f=1..150`), starboard CNC cutaway slides open (`f=150..188`) revealing giant dry outer Main Ballast Tanks packed with buoyant air | `surface_cruise=12`, `sonar_ping_1=78`, `cutaway_open_1=150` |
| `B2_VENT_AIR_FLOOD_TANKS` | `433..1008` | `7.22–16.80` | Waterline split cutaway close-up (`26→24.4 mm`): diving klaxon sounds (`f=438`), dorsal hydraulic vents swing wide open (`f=489`), trapped air erupts upward in foamy white sprays (`f=666`), camera dips beneath waterline as dense seawater floods upward through open keel grates (`f=878`), filling outer ballast tanks to `96%` | `dive_klaxon=438`, `top_vents_open=489`, `air_eruption=666`, `seawater_flood=878`, `cutaway_close_1=1008` |
| `B3_SUBMERGE_DIVING_PLANES` | `1009..1482` | `16.82–24.70` | Mode C → Mode D descending 3/4 tracking (`25→22 mm`): cutaway seals 100% (`f=1008..1045`), flooded sub loses buoyancy and slips beneath sunlit waves (`f=1152`), forward diving planes hydraulically tilt `-22°` (`f=1324`), pitching nose `-18°` down into the dark indigo abyss (`Z=-30 m`) | `submerge_slip=1152`, `diving_planes_tilt=1324`, `sonar_ping_2=1446` |
| `B4_AIR_BLOW_SURFACE_BREACH` | `1483..1980` | `24.72–33.00` | Abyss cutaway → heroic upward ocean breach crane (`25.5→24 mm`): quick cutaway opens (`f=1515`), top vents slam shut (`f=1552`) → **exact `300 ms` BGM silence (`f=1635..1653`)** → `4,500 PSI` air flasks blast water out bottom grates (`f=1653`) → cutaway seals 100% (`f=1740`) → positively buoyant sub rockets `+34°` skyward through ocean surface (`f=1863`) into monumental sunlit whitewater breach (`f=1863..1980`) | `cutaway_open_2=1515`, `top_vents_slam=1552`, `bgm_silence_start=1635`, `bgm_resume=1653`, `air_blow_blast=1653`, `cutaway_close_2=1740`, `buoyant_surge=1776`, `surface_breach=1863`, `breach_splashdown=1926` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions
- **Ocean Waterline:** `Z = 0.00 m`; deep abyssal seabed `Z = -90.0 m`; camera locked on starboard `-Y` looking `+Y` (strict 180° axis).
- **Submarine Hull (`GOYAL S MO SSN-01`):** Length `110.0 m` (`X = -55.0..+55.0 m`, bow `+X`, shrouded pump-jet propulsor `-X`), outer beam `10.4 m` (`R = 5.20 m`), inner HY-100 steel pressure hull `R = 3.85 m`, annular Main Ballast Tank cavity `1.35 m` thick (`X = -28.0..+26.0 m`), cutaway window `X = -15.8..+17.8 m`.
- **Conning Tower (Sail) & Diving Planes:** Sail centered `X = +16.0 m`, `Z_local = +5.20..+12.40 m`, chord `12.5 m`, thickness `2.80 m`; stencil **`"GOYAL S MO SSN-01"`** at `local (+15.80, -1.734, +10.35)`. Forward diving planes at `X = +34.0 m, Z_local = +0.50 m` (span `13.2 m`, chord `2.6 m`, pitch `-22°..+25°`).
- **Dorsal Vents, Ventral Grates & `4,500 PSI` Air Banks:** Six `1.34 m` hydraulic top vents along `X = -12..+16 m, Z_local = +4.66 m`; bottom flood grates along `X = -15..+17 m, Z_local = -3.44 m`; 8 golden-brass `4,500 PSI` compressed air flasks nested inside upper ballast manifold (`X = -13.4..+12.5 m, Z_local = +2.38..+3.24 m`).

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K open-ocean sunlit daylight sky).
- **2K Box-Projected PBR Materials:** `rubber_tiles` (anechoic dark-graphite outer submarine hull), `metal_plate_02` (inner HY-100 pressure hull steel & structural ribs), `rusty_painted_metal` (weathered marine-grade ventral flood grates & red valve trim), `aerial_rocks_04` (deep ocean floor).
- **Audio Samples (`audio/samples/`):** `bgm_how_submarine_dives_surfaces.ogg`, `cc0_howling_wind.wav`, `pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `cc0_sub_braam.wav`.
- **QA Hero Frames (`8`):** `(90, 280, 540, 720, 940, 1210, 1680, 1895)`.
