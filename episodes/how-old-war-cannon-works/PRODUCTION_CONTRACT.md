# PRODUCTION CONTRACT — `how-old-war-cannon-works` (#14, V19 Native 4K)

- **Episode Slug:** `how-old-war-cannon-works`
- **Title:** How an Old War Cannon Works
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`)
- **Audio Version:** `v1_old_war_cannon_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/cannon_contract.py`](src/cannon_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Golden-Hour 18th-Century Wooden Warship Gun Deck (`kloppenheim_06_puresky` 4K `.exr` HDRI + crisp `0.9°` low golden-hour sun raking across salt-weathered oak deck planks, dark timber bulwarks, and sunlit open ocean through the open gunport)**. Warm amber-gold black-powder ignition inside the machined bronze breech cutaway contrasts dramatically against the deep weathered oak deck and bright sunlit sea.
2. **Hero Signature Money-Shot:** True-scale **1776 24-Pounder Cast-Bronze Naval Long Gun (`148 mm` smoothbore, `2.80 m` barrel along `+X`, bore centerline `Z = 0.96 m`)** mounted on a stepped oak 4-truck naval carriage with thick `65 mm` braided hemp breeching ropes anchored to iron bulwark ringbolts, delivering a **4-Stage Mechanical Climax**:
   - **Cloth Black-Powder Bag & Solid Iron Cannonball Ram** inside a CNC-machined solid wall-thickness `-Y` bronze barrel cutaway (`45–75 mm` real wall thickness),
   - **Burning Slow-Match Lighting Loose Priming Powder at Rear Touchhole** → flame jet plunging down the `6 mm` vent → solid black-powder grains flashing into **1,000× expanding superheated gas**,
   - **Supersonic Iron Cannonball Muzzle Eruption** (`Mach 1.4`, billowing white potassium-sulfide smoke plume, molten amber-gold AgX flash, and supersonic Mach shock cone over golden-hour ocean),
   - **Newton's 3rd Law Oak Carriage Recoil (`-1.45 m` stroke)** violently yanked dead still by **razor-taut thick hemp breeching ropes**!
3. **Exact Director-Approved Verbatim Script (`75 words`, `26.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.08–7.34 s`):** *"Crewmen ram a cloth bag of black powder down a bronze cannon barrel. Next, they shove a solid iron cannonball tightly against the charge."*
   - **B2 (`7.55–16.29 s`):** *"A burning match lights loose powder at the tiny rear touchhole. Fire jets inside, flashing solid grains into superheated gas expanding a thousand times."*
   - **B3 (`16.72–20.93 s`):** *"Trapped inside the breech, crushing pressure blasts the iron ball faster than sound."*
   - **B4 (`21.12–25.36 s`):** *"Equal recoil hurls the heavy carriage backward until thick deck ropes yank it still."*
4. **Orchestral & Real-Foley Sonic Palette:** Dramatic 18th-century naval C-minor/Dorian orchestral score — Contrabass, driving Baroque Cello ostinato, Viola/Tremolo strings, heroic French Horns, Brass fanfare, concert Timpani, and authentic military field Snare Drum (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_old_war_cannon_works.ogg`) with **exact `300 ms` true digital BGM silence (`f = 984..1002`, peak `0.00000`)** right before the thunderous black-powder blast; layered real CC0/PD Foley (`pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`) for wooden ramrod thump, heavy iron ball clank, touchhole powder sizzle-whoosh, cannon boom, supersonic iron-ball whistle, wooden carriage wheel rumble, and taut hemp rope creak-snap.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid bronze wall-thickness cutaway, cloth powder bag, smoldering slow-match sparks, 6 mm vent flame jet, AgX amber-gold gas expansion, Mach cone, and catenary-to-taut hemp breeching ropes. Official channel mark **`"GOYAL S MO 1776"`** physically cast in raised weathered bronze relief on the `-Y` reinforce band at `(0.76, -0.155, 1.02)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1560` @ `60 fps`, `26.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_LOAD_POWDER_BALL` | `1..450` | `0.00–7.50` | Mode C golden-hour warship cutaway (`46→54 mm`): oak ramrod pushes scarlet cloth black-powder bag down bronze bore (`f=18..174`), then shoves solid `24 lb` iron cannonball tightly against charge (`f=240..396`) beside `"GOYAL S MO 1776"` | `powder_ram_start=18`, `powder_ram_thud=174`, `ball_ram_start=240`, `ball_seat_clank=396` |
| `B2_TOUCHHOLE_IGNITION` | `451..1002` | `7.52–16.70` | Rear breech & touchhole macro (`58→66 mm`): burning slow-match lights loose priming powder at `6 mm` touchhole (`f=532`), fire jets downward inside cutaway chamber (`f=672`), solid black-powder grains flash into molten amber-gold 1,000× expanding gas (`f=744..980`) → **exact `300 ms` BGM silence (`f=984..1002`)** | `match_approach=468`, `touchhole_spark=532`, `flame_jet_inside=672`, `powder_flash=744`, `pressure_surge=888`, `bgm_silence_start=984`, `bgm_resume=1002` |
| `B3_SUPERSONIC_BLAST` | `1003..1266` | `16.72–21.10` | **Golden-Hour Exterior Muzzle Climax (`38→68 mm`)**: crushing breech pressure detonates (`f=1002`), solid iron ball erupts from flared bronze muzzle through billowing white smoke & amber fire plume (`f=1122`), tearing faster than sound with Mach shock cone over sunlit sea (`f=1194`) | `cannon_blast=1002`, `muzzle_exit=1122`, `sonic_crack=1194` |
| `B4_CARRIAGE_RECOIL_ROPE` | `1267..1560` | `21.12–26.00` | **Warship Deck Recoil Payoff (`36→42 mm`)**: equal recoil hurls the 2.5-ton bronze barrel & oak 4-truck carriage `-1.45 m` backward across oak planks (`f=1288..1478`), thick `65 mm` hemp breeching ropes snap razor-taut yanking it dead still (`f=1478`), smoke drifts past `"GOYAL S MO 1776"` (`f=1512..1560`) | `recoil_start=1288`, `rope_taut_snap=1478`, `carriage_settle=1512` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (1776 24-Pounder Bronze Naval Cannon)
- **Deck & Bore Axis:** Oak warship gun deck at `Z = 0.00 m`; cannon bore axis along `+X` at `Y = 0.00 m`, `Z = 0.96 m`; cutaway opens on `-Y` toward camera (`cam_y <= -0.80 m`).
- **Cast-Bronze Barrel (`2.80 m`):** Cascabel button at `X = -0.22 m`; cascabel neck rope loop at `X = -0.14 m`; breech face `X = 0.00 m`; powder chamber `X = 0.00..0.46 m` (`148 mm` ID, `290 mm` OD at breech tapering to `215 mm` at chase); drilled `6 mm` touchhole vent at `X = 0.06 m, Z = 0.96..1.105 m`; trunnions at `X = 1.18 m`; flared muzzle face at `X = 2.68 m`.
- **Ammunition & Ramrod:** Scarlet wool/linen black-powder cartridge bag (`L = 0.34 m, R = 0.069 m`, seated `X = 0.02..0.36 m`); braided hemp wadding (`X = 0.3635..0.3995 m`, `3.5 mm` clear of bag & `2.0 mm` clear of ball); solid cast-iron `24 lb` cannonball (`R = 0.0705 m`, seated center `X = 0.472 m`); ash-wood ramrod entering from muzzle `+X` (`+2 mm` contact clearance).
- **Oak Truck Carriage & Hemp Breeching Ropes:** Stepped oak cheeks (`X = -0.28..+1.58 m`, `Y = ±0.34 m`), four solid elm truck wheels (`R = 0.21 m`, axles at `X = -0.05 m` & `+1.36 m`, `Z = 0.21 m`); warship timber bulwark with gunport at `X = 2.55 m`, iron ringbolts at `(2.55, +0.72, 0.88)` & `(2.55, -0.98, 0.70)`; `65 mm` braided hemp breeching rope loops snugly around cascabel neck (`X = -0.14 m, r = 0.066 m`); recoil travel `ΔX = -1.45 m`.
- **Channel Relief Mark:** `"GOYAL S MO 1776"` cast in raised bronze flush on the `-Y` upper reinforce (`phi = 138°`, tilt `-42°`) at `(0.79, -0.109, 1.058)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (4K golden-hour maritime sky).
- **2K Box-Projected PBR Materials:** `Metal017` / `Metal008` (aged patinated cast bronze barrel + burnished machined cutaway rim), `brown_planks_03` / `weathered_planks` (weathered salted warship deck planks & stepped oak carriage), `Metal053C` / `rusty_metal_02` (pitted forged iron cannonball & bulwark ringbolts), `hessian_230` / `Rope001` (scarlet black-powder cloth bag & braided 65 mm hemp breeching rope).
- **Audio Samples (`audio/samples/`):** `bgm_how_old_war_cannon_works.ogg`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`.
- **QA Hero Frames (`8`):** `(110, 340, 545, 840, 1050, 1196, 1365, 1485)`.
