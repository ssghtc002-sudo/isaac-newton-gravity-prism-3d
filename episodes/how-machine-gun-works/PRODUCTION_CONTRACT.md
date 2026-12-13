# PRODUCTION CONTRACT — `how-machine-gun-works` (#03 V19 Native 4K)

- **Episode Slug:** `how-machine-gun-works`
- **Title:** How a Machine Gun Fires Nonstop
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1800` frames (`30.00 s`), `HARD_CUT_PRE_FRAMES = ()` (100% Continuous Bullet-Time One-Take).
- **Audio Version:** `v1_mg240_openbolt_30s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / `OIDN_GPU=1`), scene-referred `AgX - Punchy`, linear `Fog Glow` halation, 6-blade bokeh (`f/5.6–6.8`), `use_motion_blur = True`.
- **SSOT:** [`src/mg_contract.py`](src/mg_contract.py) (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode & 4K `.exr` HDRI:** **Mode C — Arid Desert Tripod Firing Lane** powered by Poly Haven `kloofendal_48d_partly_cloudy_puresky` 4K 32-bit `.exr` HDRI + crisp `0.8°` desert sun key casting razor shadows across sun-baked sandstone/gravel berms (`aerial_rocks_04` 2K PBR), weathered dark-parkerized steel (`metal_plate` 2K PBR), and olive-drab wooden ammo crate (`wood_plank_wall` 2K PBR) — ZERO muddy volumetric fog blobs.
2. **Hero Signature Money-Shot:** Heavy tripod-mounted **7.62×51mm NATO Open-Bolt Medium Machine Gun (`GOYAL S MO MG-240`, M240/FN MAG architecture)** aligned along `+X` bore axis `(Y=0, Z=0)` with a **solid CNC-machined `-Y` receiver & gas-block cutaway** (beveled steel wall thickness + sapphire sight strip) exposing every linked mechanism inside one continuous world:
   - Pivoting **steel sear catch** dropping clear when the trigger is held (`f=147`);
   - Heavy **open bolt & operating-rod slide** slamming forward (`f=262`), stripping a real Blendkit 7.62mm brass round from the M13 disintegrating steel belt (`f=311`), locking shut (`f=487`), and igniting on a fixed firing pin (`f=536`);
   - Ultra-slow-mo barrel race past the **under-barrel gas port (`X = +0.470 m`)** where blazing amber gas bleeds down (`f=744`) and kicks the **long-stroke steel gas piston** rearward (`f=867`), unlocking the bolt (`f=932`) and flinging glowing brass & links clear (`f=996`);
   - Top-cover **cam-driven feed lever & pawl** pulling the next belt link across (`f=1135..1187`) as the coiled **drive spring** loops the cycle nonstop at **10 rounds/second (`600 RPM`)** (`f=1377..1551`), before trigger release (`f=1554`) snaps the sear back up to lock the bolt OPEN (`f=1618`) so the cherry-amber chamber cools in desert air!
3. **Verbatim Director-Approved Script (`92 words`, `30.00 s`, `rate="+0%"`, `atempo=1.000`, ZERO meta-intros):**
   - `s1 (0.08–3.10 s)`: *"Hold a machine gun's trigger down, and a metal catch drops away."*
   - `s2 (3.35–6.48 s)`: *"A heavy open bolt slams forward, stripping a round from the belt."*
   - `s3 (6.72–9.86 s)`: *"It shoves the cartridge home, locks shut, and fires instantly."*
   - `s4 (10.50–13.58 s)`: *"As the bullet speeds away, hot gas bleeds through a barrel port."*
   - `s5 (13.92–17.53 s)`: *"That gas kicks a piston back, unlocking the bolt and flinging brass clear."*
   - `s6 (17.90–20.54 s)`: *"Meanwhile, a lever pulls the next belt link across."*
   - `s7 (20.88–23.75 s)`: *"A drive spring loops this nonstop, ten rounds a second."*
   - `s8 (25.80–29.34 s)`: *"Let go, and the catch locks the bolt open so the hot chamber cools."*
4. **Orchestral & Foley Sonic Palette (`v1_mg240_openbolt_30s`):**
   - **BGM (`FluidSynth` + `FluidR3_GM.sf2` → `audio/samples/bgm_how_machine_gun_works.ogg`):** Driving D-minor desert tactical percussion (Timpani, Taiko, Snare/Tom ostinato) + Cello/Contrabass mechanical pulse + French Horns & Brass Section swells, executing an **exact `300 ms` true digital silence (`f=1356..1374`, `peak = 0.00000`)** immediately before the `"ten rounds a second"` full-auto burst climax (`f=1377`), resolving into a heroic open-bolt desert cooling chord.
   - **Real CC0/PD Foley (`±1f` synced to `EV`):** Arid desert wind bed (`cc0_howling_wind.wav`), crisp trigger sear drop *CLINK*, heavy steel bolt slam & belt-strip zip, locking-block *CLACK*, thunderous real `pd_gunshot_a/b/c.wav` + `pd_explosion_blast.wav` single shot & **exact 10 rds/sec (`100 ms` period) 30-round full-auto burst**, pressurized slow-mo gas-port hiss & long-stroke piston thump, tumbling brass casing & steel M13 link clatter, feed-pawl ratchet click, coiled drive-spring snap, and unmistakable final **open-bolt catch lock CLANK** + hot-chamber thermal cooling sizzle/ticks.
5. **Diegetic Storytelling, Branding & Pixel-Locked Subtitles:**
   - **ZERO floating 3D text plaques.** Official channel mark **`"GOYAL S MO MG-240"`** physically stamped on the opaque CNC steel `-Y` receiver plate at `(-0.065, -0.0465, -0.012)` (zero 2D watermark).
   - **Subtitles:** `DejaVuSans-Bold.ttf`, `62 px`, natural sentence case, `1–3` words (`<= 22` chars), `#FFFFFF` + `4 px` `#000000` outline + `2 px` shadow, locked at `margin_v = 390` (`Y ≈ 1500 px`, `NDC Y = -0.562`).

---

## 2. Continuous 4-Beat One-Take Architecture (`1..1800` @ `60 fps`, ZERO Cuts)

| Beat | Frames | Time (s) | Continuous Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_OPEN_BOLT_FIRE` | `1..600` | `0.00–10.00` | Desert tripod hero 3/4 (`32→42 mm, f/5.8→6.4`) glides into CNC `-Y` receiver cutaway: trigger pulls, sear drops clear, heavy open bolt slams forward stripping a 7.62mm belt round, locks shut, and fires with AgX amber flash | `trigger_pull=63`, `sear_drop=147`, `bolt_slam_start=262`, `round_strip=311`, `bolt_lock_shut=487`, `shot_1_fire=536`, `muzzle_exit_1=548` |
| `B2_GAS_PISTON_EJECT` | `601..1068` | `10.02–17.80` | Slow-mo tracking macro (`42→46→40 mm, f/6.6`) races along barrel cutaway past under-barrel gas port (`X=+0.470`), follows fiery gas kicking the steel piston rearward, unlocking bolt, and flinging brass & M13 link clear | `gas_port_bleed=744`, `piston_kick=867`, `bolt_unlock=932`, `brass_eject_1=996` |
| `B3_BELT_LOOP_BURST` | `1069..1548` | `17.82–25.80` | Top-cover cam & pawl macro (`40→36→24 mm, f/6.6→5.8`): feed lever pulls next belt link across, drive spring snaps bolt forward → `300 ms` BGM silence → pull back to full tripod wide as gun unleashes 30 rounds at exact `10 rds/sec` | `feed_lever_pull=1135`, `belt_link_snap=1187`, `drive_spring_loop=1299`, `bgm_silence_start=1356`, `bgm_resume=1374`, `burst_start=1377` |
| `B4_OPEN_BOLT_COOL` | `1549..1800` | `25.82–30.00` | Heroic close-3/4 glide (`24→36 mm, f/5.8→6.2`): trigger released, sear snaps UP catching bolt OPEN with heavy steel CLANK; cherry-amber chamber vents cooling wisps & desert heat shimmer past `"GOYAL S MO MG-240"` receiver plate | `burst_end=1551`, `trigger_release=1554`, `bolt_lock_open=1618`, `chamber_cool_hiss=1692` |

---

## 3. Canonical World Coordinates & Real Assets (`src/cc0_assets.py`)
- **Axis & Convention:** Bore points `+X` along `(Y = 0.0, Z = 0.0)`, Up `+Z`, Camera side `-Y`, Belt feed enters from `+Y` left ammo crate, brass & M13 links eject out `-Y` / bottom chutes.
- **Geometry Envelope (`L = 1.245 m`):** Buttstock `-0.440..-0.200` → Receiver & cutaway `-0.200..+0.160` (`bolt` open `-0.135` → locked `+0.025`, stroke `0.160 m`) → Chamber `+0.065..+0.138` → Heavy barrel `+0.138..+0.760` + flash hider `+0.760..+0.805` → Under-barrel gas tube (`Z = -0.034`, port `X = +0.470`, piston stroke `+0.455 → +0.295`) → M192 desert tripod pivot `X = +0.040`, desert ground `DECK_Z = -0.56 m`.
- **Verified Assets:** Blendkit 7.62mm brass cartridges (`833be23b-62ea-4ebb-8659-e3a642166907`), Poly Haven `kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI, `metal_plate`, `aerial_rocks_04`, `wood_plank_wall` 2K PBR maps.
- **QA Hero Frames (`8`):** `(150, 315, 538, 750, 895, 1165, 1445, 1695)`.
