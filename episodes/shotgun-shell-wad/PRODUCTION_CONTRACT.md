# PRODUCTION CONTRACT — `shotgun-shell-wad` (V19 Native 4K)

- **Episode Slug:** `shotgun-shell-wad`
- **Title:** How a Shotgun Shell Fires 9 Bullets At Once
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_shotgun_shell_wad_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.8–6.8`, `use_motion_blur = True`).
- **SSOT:** [`src/shotgun_contract.py`](src/shotgun_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Outdoor Autumn Shooting Range** (`autumn_field` 4K 32-bit `.exr` HDRI driving crisp golden-hour autumn sunlight, warm brass/blued-steel speculars, and glowing translucent ruby-red shell scatter, framed against wooden target posts & clay pigeon range bokeh at `Y = +1.8..+9.0 m` with dark ground bokeh behind lower-third subtitles).
2. **Hero Signature Money-Shot:** Real 18-part Blendkit SPAS-12 Tactical Shotgun (`5b52071b-f6c1-40da-a316-99ec940176b5`, `155,272` verts, aligned along `+X` with bore at `Y = 0, Z = 0`) paired with a translucent ruby-red `70 mm` 12-gauge `00` Buckshot cutaway shell, high-brass 209 primer, articulated 1-piece white polymer shot cup / wad (gas seal skirt + accordion cushion pleats + 4-petal sleeve), and **9 gleaming `8.38 mm` copper/lead `00` buckshot pellets** (`3×3` non-overlapping tiers) inside a machined cutaway smoothbore steel barrel with choke taper — tracked by a **unique Front-3/4 Parachute Wrap-Around One-Take**: pushing from golden SPAS-12 exterior into breech ignition, dollying alongside the crushed accordion wad down the barrel, sweeping *ahead* of the muzzle as aerodynamic drag rips all 4 plastic petals backward (`0° → 115°`) like a flower parachute, then pulling wide across the autumn range as all 9 supersonic pellets fan into a 3D wall of lead while the empty wad tumbles behind.
3. **Direct Word-1 Mechanism Script (`~71 words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.10–3.92 s`):** *"When a shotgun fires, a single firing pin strikes a red shell packed with nine heavy steel pellets."*
   - **B2 (`4.02–7.95 s`):** *"Exploding powder slams a plastic cup called a wad, pushing all nine pellets down the barrel together."*
   - **B3 (`8.08–12.20 s`):** *"At the muzzle, air resistance rips the four plastic petals open like a parachute, releasing every pellet at once."*
   - **B4 (`12.58–15.88 s`):** *"While the empty plastic cup tumbles away, nine supersonic pellets fan out into a devastating wall of lead."*
4. **Orchestral & Real-Foley Sonic Palette:** Driving rhythmic low strings, cello/viola ostinato, crisp autumn brass swells, and timpani (`FluidSynth` orchestral score) + metallic firing-pin snap (`f=148`), sharp primer crack (`f=156`), deep 12-gauge breech boom (`f=195`), pressurized polymer-seal bore whoosh (`f=255..515`), explosive muzzle uncork (`f=515`), aerodynamic plastic-petal rip (`f=565`), **exact `333 ms` true digital BGM silence (`f = 735..755`)**, and supersonic 9-pellet crack + tumbling plastic clatter (`f=760..790`).
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics explained purely via translucent ruby cutaway hull, molten amber-gold AgX propellant gas sealed behind the wad, physical accordion pleat compression (`1.0 → 0.42`), 4-petal parachute bloom, and 9 conical slipstream trails. Official channel mark **`"GOYAL S MO 12GA"`** physically engraved on the SPAS-12 steel receiver (`(-0.115, -0.026, -0.008)`) and stamped onto the brass shell headstamp (`(-0.080, 0, 0)`) — ZERO 2D watermark.
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_PIN_IGNITE` | `1..240` | `0.00–4.00` | Golden autumn SPAS-12 3/4 exterior (`44→54 mm, f/5.8–6.4`) gliding straight into cutaway crimson shell breech: firing pin snaps forward (`f=148`), 209 primer sparks (`f=156`), powder bed detonates amber-gold (`f=195`) | `pin_strike=148`, `primer_flash=156`, `powder_ignite=195` |
| `B2_WAD_BARREL` | `241..480` | `4.02–8.00` | **Parallel Smoothbore Dolly (`55→56 mm, f/6.6–6.8`)**: breech blast crushes accordion wad cushion (`1.0→0.42 @ f=255`), sealing hot gas behind the 4-petal cup while all 9 packed `00` pellets accelerate downbore past midpoint (`f=385`) | `wad_compress=255`, `barrel_mid=385` |
| `B3_PARACHUTE_EXIT` | `481..740` | `8.02–12.33` | **Signature Front-3/4 Parachute Wrap-Around (`54→46 mm, f/6.6–6.2`)**: shot column bursts out choke taper (`X=+0.450 @ f=515`); aerodynamic drag rips 4 plastic petals open `0°→115°` like a flower parachute (`f=565..720`) releasing all 9 pellets | `muzzle_exit=515`, `petals_peel=565`, `bgm_silence_start=735` |
| `B4_SWARM_FINALE` | `741..960` | `12.35–16.00` | **Climax Pull-Back Ballistic Swarm (`46→36 mm, f/6.2–5.8`)**: `333 ms` silence (`f=735..755`), then wide autumn tracking as 9 supersonic pellets fan into a 3D wall of lead (`f=760`) while the empty 4-petal wad tumbles behind (`f=790`) | `bgm_resume=755`, `pellet_spread=760`, `wad_tumble=790` |

---

## 3. Canonical World Coordinates & Blendkit SPAS-12 Alignment

- **Blendkit SPAS-12 (`5b52071b-f6c1-40da-a316-99ec940176b5`):** 18 separate meshes (`Part_1_low`..`Part_18_low`, `155,272` verts total).
- **Native Bounds:** `min = (-0.0373, -0.4239, -0.1080)`, `max = (+0.0373, +0.4239, +0.1080)`, `size = (0.0746, 0.8478, 0.2160) m`.
- **World Alignment Transform:** Rotate XYZ Euler `(0°, 0°, +90°)` (`native -Y → +X muzzle`, `native -X → -Y camera-facing right/charging side`, `native +Z → +Z up`) + offset `(+0.0261, 0.0, -0.0580) m` so bore sits cleanly on `(Y = 0, Z = 0)`.
- **Verified Landmarks:**
  - Stock rear: `X = -0.398 m` | Breech / 209 primer: `X = -0.080 m` | Chamber: `X = -0.080..-0.010 m`
  - Smoothbore cutaway barrel: `X = -0.010..+0.450 m` (`18.53 mm` bore `R=0.009265 m`, choke taper `X=+0.415..+0.450 m` to `17.63 mm`)
  - 12-gauge `70 mm` shell: brass head (`16 mm`), powder bed (`12 mm`), articulated wad (`41 mm`, 4 petals @ `45°/135°/225°/315°`), 9× `8.38 mm` `00` pellets (`3×3` staggered tiers)
  - In-world marks `"GOYAL S MO 12GA"`: steel receiver `(-0.115, -0.026, -0.008)` + brass headstamp `(-0.080, 0.0, 0.0)`

---

## 4. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **Hero Shotgun:** Blendkit `5b52071b-f6c1-40da-a316-99ec940176b5` (18-part SPAS-12 Tactical Shotgun, `155,272` verts).
- **32-bit `.exr` HDRI:** Poly Haven `autumn_field` (4K `autumn_field_4k.exr` golden outdoor shooting-range IBL).
- **2K Box-Projected PBR Materials:** `metal_plate` (parkerized/blued shotgun steel & cutaway barrel), `wood_plank_wall` (weathered timber target posts & shooting bench), `brown_mud_leaves_01` (autumn range earth & fallen-leaf bokeh floor).
- **QA Hero Frames (`8`):** `(24, 160, 258, 390, 522, 635, 795, 925)`.
