# PRODUCTION CONTRACT — `how-bulletproof-glass-works` (Episode #11, Native 4K One-Take)

- **Episode Slug:** `how-bulletproof-glass-works`
- **Title:** How Bulletproof Glass Stops a Bullet (Purposeful Outer Shatter, Mushroom Flatten, Hertzian Cone, PVB Stretch & Polycarbonate Trampoline)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`), **ZERO hard cuts** (`HARD_CUT_PRE_FRAMES = ()`)
- **Audio Version:** `v1_bulletproof_glass_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Cloud QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow` halation, 6-blade bokeh, zero closeup CA, `use_motion_blur = True`).
- **SSOT:** [`src/glass_contract.py`](src/glass_contract.py) (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode A — Matte Teal Ballistics Studio** (`linear (0.016, 0.210, 0.286)` matte dark-teal cyclorama sweep + real 32-bit `.exr` HDRI `studio_small_09` IBL gated via `LightPath.Is Camera Ray`) contrasting dramatically against emerald-edged soda-lime ballistic glass, optically clear bluish polycarbonate, warm gilding-copper 9mm FMJ slug, machined dark-steel clamping frame, and prismatic internal fracture caustics (`LightPath.Is Shadow Ray -> Transparent BSDF`).
2. **Hero Signature Money-Shot:** Precision CNC cross-section cutaway of a **7-layer `30 mm` UL 752 laminated ballistic glass stack** (`HERO_SCALE = 10.0`: `1 mm` physical = `0.010 m` studio world) bolted inside a heavy machined steel test rig engraved **`"GOYAL S MO BALLISTICS"`**. The camera opens on a crisp 3/4 macro as a spinning copper-jacketed `9×19mm` bullet (`bullet_9mm_parabellum.glb`) rockets in and slams the hard outer glass plate, shattering it **on purpose** to crush the soft nose into a **blunt copper-lead mushroom**; tracks smoothly along the polished `Y = 0` cutaway face as spiderweb fractures widen into a **48° Hertzian stress cone** across the middle glass core; watches dual tough **PVB plastic interlayers** stretch elastically to soak up kinetic force; and sweeps around to the rear **flexible polycarbonate spall shield** bowing outward `8.8 mm` (`0.088 m` world) like a translucent trampoline — halting the flattened slug and trapping every razor-sharp shard completely safely with zero exiting spall.
3. **Staged Real 3D Assets (`episodes/how-bulletproof-glass-works/assets/`):** `bullet_9mm_parabellum.glb`, `bullet_9mm_cad.stl`, `pistol_glock_9mm.glb`, `high_speed_camera.glb`, `lab_tripod_full.glb`, `optical_bench_tripod.glb`, `machinist_bench_vise.glb`, `heavy_c_clamp.stl`, `steel_pipe_clamp.glb`, `studio_flood_light.glb` + smooth 2K AmbientCG PBR (`Metal009`, `Metal046B`, `Metal048B`, `MetalPlates003`, `Rubber004`) + Poly Haven (`metal_plate_02`) + 4K `.exr` HDRI (`studio_small_09`).
4. **Exact Director-Approved Verbatim Word-1 Script (`76 words`, `26.00 s`, `rate = +0%`, `atempo = 1.000`, ZERO meta-intros):**
   - `B1 (0.08–7.81 s)`: *"When a speeding bullet hits bulletproof glass, the hard outer layer shatters on purpose. That crunch flattens the soft metal tip into a blunt mushroom."*
   - `B2 (8.04–12.07 s)`: *"Next, the cracked glass spreads that deadly punch outward in a wide cone."*
   - `B3 (12.30–16.33 s)`: *"Behind it, tough plastic layers between the glass stretch to soak up the force."*
   - `B4 (16.64–25.31 s)`: *"Finally, a flexible polycarbonate sheet on the back bows outward like a trampoline. It traps the flattened slug and every razor-sharp shard completely safely."* *(+ `0.69 s` clean safe-trap pullback & radiant orchestral decay outro)*
5. **Orchestral & Real-Foley Sonic Palette (`FluidSynth` + Curated CC0/PD WAVs):**
   - **Score (`gen_bgm.py`):** F-minor crystalline chamber-orchestra kinetic tension (sparkling celesta & concert harp arpeggios, glassy pizzicato strings, glockenspiel/marimba fracture harmonics, taut bowed cellos & tremolo strings, rising French horns & deep brass pressure swell) → **EXACT `300 ms` true digital BGM silence (`0.00000`)** across `f = 1260..1278` (`21.000..21.300 s`) right before the trampoline dead-stop catch → radiant F-major full-orchestra brass, strings, harp & choir safe-trap payoff. Cached portably as `audio/samples/bgm_how_bulletproof_glass_works.ogg`.
   - **Foley (`gen_sfx.py`):** Real curated CC0/PD recordings (`cc0_glass_tap.wav`, `pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`) layered with crisp supersonic 9mm whiz (`f = 36`), hard outer glass shatter crunch (`f = 66, 203`), dense copper-lead mushroom squash thud (`f = 300, 318, 440`), spreading crystalline spiderweb Hertzian cone crackle (`f = 521, 561, 700`), elastic rubbery PVB membrane stretch groan (`f = 798, 890, 950`), and deep trampoline polycarbonate bass thump & dead-stop elastic rebound (`f = 1068, 1169, 1228, 1276`).
6. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques and ZERO 2D watermark overlays. Channel branding **`"GOYAL S MO BALLISTICS"`** is CNC-engraved directly onto the top machined steel clamping rail of the ballistics test frame (`Z = +0.268 m`, permanently clear of bottom subtitles) with a secondary subtle plate stamp on the lower clamp collar (`"GOYAL S MO • UL-752"`).
7. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks (`max_chars = 22`), `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390` (`Y = 1470–1540 px`, `NDC Y = -0.562`), `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, zero boxes.

---

## 2. Canonical Macro World Coordinates (`HERO_SCALE = 10.0`: `1 mm` = `0.010 m`)

| Component / Layer | Physical UL-752 Spec | World X Range (m) | Key Dimensions & Physics |
|---|---|---|---|
| **9×19mm FMJ Bullet** | `9.02 mm` dia × `15.2 mm` | `-0.3400 .. +0.3180` | `R = 0.0451 m`, streaks along `Y = 0, Z = 0`; impacts `X = 0.000` at `f = 66`; flattens to blunt mushroom (`1.72×` dia, `0.54×` len) by `f = 440`; dead stop nested cleanly inside polycarb pocket at `f = 1276` (`0.306 m` settled) |
| **L1 Outer Strike Glass** | `8.0 mm` tempered soda-lime | `+0.0000 .. +0.0800` | Brittle hard armor face (`IOR 1.52`, emerald edge tint); shatters radially on purpose (`f = 66..280`) to blunt bullet nose |
| **L2 PVB Interlayer #1** | `2.0 mm` viscoelastic PVB | `+0.0800 .. +0.1000` | Optically clear polymer film (`IOR 1.48`); elastically stretches (`+0.022 m`) binding outer glass fragments |
| **L3 Middle Glass Core** | `8.0 mm` annealed glass | `+0.1000 .. +0.1800` | Propagates `48°` Hertzian fracture cone (`f = 521..700`) widening load footprint from `R = 0.076` to `0.160 m` |
| **L4 PVB Interlayer #2** | `2.0 mm` viscoelastic PVB | `+0.1800 .. +0.2000` | Deep tough plastic stretch (`+0.036 m`, `f = 798..950`) soaking up kinetic punch & locking internal shards |
| **L5 Inner Glass Ply** | `4.0 mm` backing glass | `+0.2000 .. +0.2400` | Distributes cone footprint out to `R = 0.195 m`; spiderweb fractures stay fully contained |
| **L6 PU Bonding Film** | `1.5 mm` polyurethane | `+0.2400 .. +0.2550` | High-elongation optical adhesive bonding glass stack to rear spall shield |
| **L7 Rear Polycarbonate** | `4.5 mm` Lexan spall shield | `+0.2550 .. +0.3000` | Ductile blue-edged polycarbonate (`IOR 1.585`); bows outward like a trampoline (`+0.088 m` peak -> `+0.068 m` settled bulge) trapping slug & every shard with zero exit spall |
| **Steel Test Frame** | Machined bolted clamp rig | `-0.0220 .. +0.3240` | Clamps `Z = ±0.240..±0.300`, `Y = 0.000..+0.400`; top rail engraved **`"GOYAL S MO BALLISTICS"`** (`Z = +0.268`) |

---

## 3. Continuous 4-Beat Ballistics One-Take Choreography (`1..1560` @ `60 fps`)

| Beat | Frames | Time (s) | Camera & Physical Mechanism | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_OUTER_SHATTER_MUSHROOM` | `1..476` | `0.00–7.93` | Front-3/4 macro establish of laminated stack + `"GOYAL S MO BALLISTICS"` frame → supersonic 9mm slams hard outer glass (`f=66`) → ultra-slow-mo purposeful outer glass shatter (`f=203`) → smooth push-in watching soft copper-lead nose crunch & flatten into wide blunt mushroom (`f=300..440`) | `bullet_whiz=36`, `outer_impact=66`, `outer_shatter=203`, `tip_crunch=300`, `tip_flatten=318`, `mushroom_peak=440` |
| `B2_HERTZIAN_CONE` | `477..732` | `7.95–12.20` | Smooth lateral slide along `Y = 0` cutaway cross-section as cracked middle glass fans out into a wide luminous `48°` Hertzian fracture cone (`R -> 0.195 m`) spreading the deadly punch | `crack_start=521`, `cone_spread=561`, `cone_peak=700` |
| `B3_PVB_STRETCH` | `733..992` | `12.22–16.53` | Macro cross-section glide across PVB #1 & #2 interlayers as tough plastic films bow & stretch taut (`+36 mm` world) soaking up the forward kinetic force & holding shards captive | `pvb_engage=798`, `pvb_stretch=890`, `pvb_soak_peak=950` |
| `B4_POLYCARBONATE_TRAMPOLINE` | `993..1560` | `16.55–26.00` | Dramatic rear-3/4 arc revealing flexible rear polycarbonate sheet bowing outward like a trampoline (`+88 mm` world) → `300 ms` BGM silence (`1260..1278`) → dead-stop catch & rebound (`1276`) → radiant safe-trap hero orbit & pullback confirming zero exiting shards | `polycarb_engage=1068`, `polycarb_bow=1169`, `trampoline_peak=1228`, `bgm_silence_start=1260`, `slug_dead_stop=1276`, `bgm_resume=1278`, `slug_trapped=1337`, `shards_held=1433`, `safe_payoff=1487` |

---

## 4. Verification & Hero QA Milestones
- **QA Hero Frames (`8`):** `(36, 72, 218, 444, 620, 900, 1245, 1450)` spanning supersonic bullet approach, outer glass impact strike, purposeful outer shatter, blunt copper-lead mushroom peak, wide Hertzian fracture cone, PVB plastic interlayer stretch, polycarbonate trampoline peak bow, and safe trapped slug + shards pullback.
- **Audio & Subtitle QA Targets:** `-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`, exact `300 ms` (`0.00000`) BGM silence (`f = 1260..1278`), `rate = +0%`, `atempo = 1.000`, `±1f` `EV` sync, and `0.25 s` live `ffmpeg` subtitle burn-in verification.
