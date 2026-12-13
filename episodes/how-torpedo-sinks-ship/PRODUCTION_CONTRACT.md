# PRODUCTION CONTRACT — `how-torpedo-sinks-ship` (#08, V19 Native 4K)

- **Episode Slug:** `how-torpedo-sinks-ship`
- **Title:** How a Torpedo Sinks a Giant Ship
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1920` frames (`32.00 s`)
- **Audio Version:** `v1_torpedo_sinks_ship_32s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/torpedo_contract.py`](src/torpedo_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode D — Deep Subsea Teal-Indigo Abyssal Realism with Sunlit Surface Shafts** (`kloppenheim_06_puresky` 4K `.exr` HDRI driving refracted surface daylight caustic shafts piercing down from `Z = 0.0 m` into deep maritime teal-indigo shadows `sRGB (5, 22, 36)`), accented by cold bioluminescent cyan-violet magnetometer flux fields (`~7500 K`), incandescent AgX amber-gold PBXN-103 under-keel gas plasma, and crisp overhead sunlight glinting off the Arleigh Burke-class destroyer's battleship-grey upper hull and anti-fouling crimson waterline belly.
2. **Hero Signature Money-Shot:** Real-scale **`ArleighBurke_DDG_Hull` (`155.0 m` length, `16.6 m` waterline beam, `9.30 m` draft)** and CNC-detailed **Mk 48 ADCAP Heavyweight Torpedo (`5.79 m × 0.533 m`, contra-rotating pump-jet shroud, solid wall-thickness nose magnetic-fuse cutaway)** executing the real under-keel naval **"Whip & Break-the-Back"** kill chain:
   - **No-Contact Under-Keel Dive & Magnetic Fuse Lock** (torpedo ducks past armored belt, cutaway reveals fluxgate coil sensing the steel keel `4.5 m` overhead, cutaway re-seals before blast),
   - **Open-Water PBXN-103 Detonation & `23 m` Gas Bubble Heave** (superheated gas cavity lifts amidships `+4.2 m`, hogging the warship spine),
   - **Hydrostatic Collapse Void -> `130 m/s` Upward Water-Hammer Jet** (crushing sea pressure inverts the bubble into a toroidal vacuum void, blasting a focused hydraulic hammer straight into the weakened keel and whipping the hull downward),
   - **Clean Amidships Steel Spine Fracture & Jackknife V-Sink** (hull girder snaps clean in two halves, bow and stern pivoting inward as the ocean swallows the warship).
3. **Exact Director-Approved Verbatim Script (`96 words`, `32.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +5%`, `atempo = 1.000`):**
   - **B1 (`0.06–10.74 s`):** *"A modern torpedo never even hits a warship's armored side. Instead, it dives right underneath without ever touching the hull. Inside its nose, a magnetic fuse senses the massive steel keel passing overhead."*
   - **B2 (`11.02–17.93 s`):** *"Directly beneath the middle, its warhead explodes in open water. That blast creates a gigantic gas bubble, heaving the ship's center upward."*
   - **B3 (`18.22–25.65 s`):** *"A second later, crushing ocean pressure collapses that bubble into a void. Water blasts upward like a hammer, whipping the heavy hull violently."*
   - **B4 (`25.92–31.30 s`):** *"Bent past its limit, the giant ship's steel spine snaps clean in half. The ocean finishes the rest."*
4. **Orchestral & Real-Foley Sonic Palette:** Deep naval brass, contrabass, low cello ostinato, French horns, tuba, tremolo strings, and subterranean timpani/taiko submarine tension score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_torpedo_sinks_ship.ogg`) in **C-minor / Phrygian** with **exact `300 ms` true digital BGM vacuum silence (`f = 1334..1352`, `22.23–22.53 s`, peak `0.00000`)** right as the gas bubble collapses into a void; layered real CC0/PD Foley (`pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_gunshot_a/b.wav`) for underwater pump-jet propeller rumble, active naval sonar pings, magnetic sensor hum, muffled subsea warhead boom, massive gas bubble heave & steel hogging groan, hydrostatic vacuum collapse implosion, upward water-hammer jet slam, monstrous steel-keel snapping fracture, and deep ocean plunge.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid-wall CNC nose cutaway, glowing cyan magnetometer flux rings locking onto the steel keel, AgX amber-gold gas cavity, toroidal re-entrant water-hammer jet, and fractured steel bulkhead ribs. Official channel mark **`"GOYAL S MO MK-48"`** physically stenciled in crisp naval tactical white along the starboard olive-slate torpedo warhead casing (`local (+0.45, -0.268, +0.02)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1920` @ `60 fps`, `32.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_DIVE_MAGNETIC_FUSE` | `1..660` | `0.00–11.00` | Mode D subsea macro tracking (`55→78 mm`): `GOYAL S MO MK-48` torpedo cruises past armored warship side (`f=1..244`), dives smoothly underneath keel without contact (`f=244..396`), solid CNC nose cutaway opens (`f=396..636`) exposing fluxgate magnetometer coil locking onto the massive steel keel passing `4.5 m` overhead | `torpedo_approach=18`, `sonar_ping_1=96`, `torpedo_dive=244`, `nose_cutaway_open=396`, `magnetic_flux_lock=454`, `sonar_ping_2=578`, `nose_cutaway_close=636` |
| `B2_BLAST_BUBBLE_HEAVE` | `661..1092` | `11.02–18.20` | Wide subsea cutaway profile (`32→28 mm`): sealed Mk-48 reaches amidships keel centerline (`X=0, Z=-13.8 m`), PBXN-103 warhead detonates in open water (`f=772`), superheated gas bubble expands to `R=11.5 m` (`f=772..976`), heaving warship center `+4.2 m` upward in extreme hogging bend | `warhead_detonate=772`, `bubble_expand=881`, `bubble_heave_peak=976` |
| `B3_COLLAPSE_WATER_HAMMER` | `1093..1554` | `18.22–25.90` | Subsea dramatic low-angle (`28→36 mm`): crushing hydrostatic pressure collapses bubble asymmetrically into a vacuum void (`f=1147..1352`) → **exact `300 ms` BGM silence (`f=1334..1352`)** → `130 m/s` re-entrant water-hammer jet blasts upward into amidships keel (`f=1352`), whipping the heavy hull violently downward into `-11.5°` sagging | `hydrostatic_crush=1147`, `bgm_silence_start=1334`, `bgm_resume=1352`, `water_hammer_jet=1352`, `hull_whip_impact=1454` |
| `B4_SPINE_SNAP_SINK` | `1555..1920` | `25.92–32.00` | Monumental subsea wide crane pullback (`34→24 mm`): bent past steel yield limit, destroyer's keel spine snaps clean in half amidships (`f=1704`) with fractured steel girders & venting air plumes; bow and stern jackknife into V-sink plunging into the deep teal-indigo ocean (`f=1810..1920`) | `keel_yield_groan=1625`, `keel_snap=1704`, `ocean_plunge=1810` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions
- **Ocean Surface (Waterline):** `Z = 0.00 m`; deep ocean floor at `Z = -85.0 m`; camera views from starboard subsea `-Y` looking `+Y`.
- **Arleigh Burke-Class Destroyer (`assets/destroyer_hull_real.glb`):** Length `155.0 m` along `X` (`-77.5..+77.5 m`), waterline beam `16.6 m` (`Y = -8.3..+8.3 m`), anti-fouling keel bottom at **`Z = -9.30 m`**, upper deck at `Z = +5.5 m`, amidships spine fracture plane at **`X = 0.00 m`**.
- **Mk 48 ADCAP Torpedo:** Length **`5.79 m`**, diameter **`0.533 m`** (`R = 0.2665 m`), approach along `+X` from `X = -30.0 m, Z = -6.20 m` → dives underneath hull to under-keel standoff detonation point **`(0.00, 0.00, -13.80 m)`** (`4.50 m` clean water below keel). Stencil **`"GOYAL S MO MK-48"`** on starboard warhead casing (`local (+0.45, -0.268, +0.02)`).
- **Under-Keel Gas Bubble & Water-Hammer Jet:** Bubble nucleates at `(0.00, 0.00, -13.80 m)`, peaks at `R = 11.50 m` (rising center to `Z = -11.40 m`), collapses to toroidal void `R = 2.40 m`, then fires upward `2.60 m`-radius water-hammer jet from `Z = -13.80 m` straight through keel (`Z = -9.30 m`) to surface plume (`Z = +18.0 m`).

---

## 4. Verified Asset Targets & QA Hero Frames
- **Real 3D Warship Asset:** `episodes/how-torpedo-sinks-ship/assets/destroyer_hull_real.glb` (`ArleighBurke_DDG_Hull`, `113,359` upper + `5,769` lower hull verts).
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (4K above-water sunlit sky driving surface shafts & specular water glints).
- **2K Box-Projected PBR Materials:** `metal_plate` (Mk 48 dark olive-slate torpedo shell & machined internal fuse bay), `painted_metal_shutter` (battleship-grey superstructure & riveted armor plating), `rusty_metal_02` (weathered anti-fouling crimson lower hull & torn steel fracture ribs), `aerial_rocks_04` (deep abyssal seabed).
- **Audio Samples (`audio/samples/`):** `bgm_how_torpedo_sinks_ship.ogg`, `pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`.
- **QA Hero Frames (`8`):** `(96, 270, 495, 785, 975, 1290, 1440, 1740)`.
