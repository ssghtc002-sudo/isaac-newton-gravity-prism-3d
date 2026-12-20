# PRODUCTION CONTRACT — `shoot-car-gas-tank-explode` (Season 3 Episode S3-10)

- **Episode Slug:** `shoot-car-gas-tank-explode`
- **Builder:** `build_gastank_scene` (`src/build_gastank_scene.py`)
- **Title:** What Happens When You Shoot a Car's Gas Tank? (No Spark, No Fireball, Quiet Fuel Leak)
- **Format:** 9:16 vertical (`1080×1920` FHD QA / `2160×3840` Native 4K), `60 fps`, `1050` frames (`17.50 s`), 1 editorial hook cut (`HARD_CUT_PRE_FRAMES = (78,)` from 1A macro to 1B front-3/4, continuous single-scene world throughout)
- **Audio Version:** `v1_gastank_17p5s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / AWS SageMaker), scene-referred `AgX - Punchy` CPU compositor (`Fog Glow`, 6-blade bokeh, zero CA, `use_motion_blur = True`).
- **SSOT:** [`src/gastank_contract.py`](src/gastank_contract.py) (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Golden-Hour Concrete Proving Ground** (`kloppenheim_06_puresky` 4K `.exr` HDRI + warm low-angle `1.0°` golden sun casting crisp shadows across a weathered concrete proving-ground pad + distant concrete Jersey barriers + rear car quarter-panel silhouette).
2. **Hero Signature Money-Shot:** A stamped ribbed steel automotive fuel tank (angled filler neck, top fuel pump flange with 8 hex bolts, supply/return fuel lines, rubber-isolated steel straps) mounted on a welded steel proving-ground test cradle stenciled **`GOYAL S MO`**. A real 9mm FMJ copper-lead bullet (`bullet_9mm_parabellum.glb`) rips straight into the steel wall — **DEAD SILENCE** (`350 ms` true digital mute), zero fireball, just a crisp clean round entry hole. An in-place CNC front cutaway opens smoothly to reveal translucent pale-amber liquid gasoline (`Transmission=0.92, Rough=0.03, IOR=1.44` + `VolumeAbsorption`) sloshing across the lower 65%, fuel pickup sock, and a gently shimmering hydrocarbon vapor headspace above, while the cold lead bullet glides straight through with ZERO spark. The cutaway seals cleanly back to solid exterior steel as a quiet glossy amber stream of gasoline arcs out of the bullet hole onto the sunlit concrete pad, forming a realistic glossy wet puddle.
3. **Staged Real Assets (`episodes/shoot-car-gas-tank-explode/assets/`):** `bullet_9mm_parabellum.glb`, `pistol_glock_9mm.glb` + 4K `.exr` HDRI (`kloppenheim_06_puresky`) + 2K PBR maps (`concrete_floor_worn_001`, `Concrete033`, `Metal046B`, `Metal009`, `Metal048B`, `Rubber004`).
4. **Exact Locked Verbatim Script (`52 words`, `17.50 s`, `en-US-BrianNeural`, `rate = +0%`, `atempo = 1.000`):**
   - *"A bullet rips straight into a car's gas tank. You expect a massive fireball. Nothing happens. Liquid gasoline cannot burn on its own. It needs the right mix of gas vapor and a hot spark. A normal lead bullet makes no spark. It just punches a hole, and the gas quietly leaks out."*
5. **Orchestral & Real-Foley Sonic Palette (`FluidSynth` + `assets/sfx_library/`):**
   - **Score (`gen_bgm.py`):** D-minor cinematic suspense strings + accelerating timpani swell (`0.00–4.12 s`) → **EXACT `350 ms` true digital BGM silence (`0.00000`)** across `f = 249..270` (`4.150..4.500 s`) → calm minimal solo cello + gentle chamber strings & minimal harp droplets (`4.50–17.35 s`). Cached as `audio/samples/bgm_shoot_car_gas_tank_explode.ogg`.
   - **Foley (`gen_sfx.py`):** 100% real CC0 studio WAVs via `studio_sfx_engine` (`0` synth violations) — pistol crack, supersonic 9mm whiz, crisp steel puncture clang/tear (zero explosion!), CNC cutaway slide, liquid slosh, vapor hiss, silent cold plunge, and gentle gasoline trickle/drip onto concrete.
6. **Diegetic Branding & Pixel-Locked Subtitles:** Zero floating 3D plaques, zero 2D overlays. **`GOYAL S MO`** is matte-stenciled physically on the welded steel test cradle front beam (`Z = 0.635 m`). Pixel-locked 1–3 word natural sentence-case subtitles (`DejaVuSans-Bold.ttf`, `62 px`, `margin_v = 390`, `NDC Y = -0.562`), ending cleanly `1.86 s` before the final frame.

---

## 2. Canonical World Coordinates & Beat Sheet (`1..1050` @ `60 fps`)

| Subshot / Beat | Frames | Time (s) | Camera & Physical Mechanism | Key Events (`EV`) |
|---|---:|---:|---|---|
| `1A_macro_bullet_rip` | `1..78` | `0.00–1.30` | `85mm, f/2.2` macro Mute Test riding alongside spinning 9mm FMJ ripping toward ribbed steel gas tank wall | `pistol_fire=6`, `bullet_whiz=24` |
| `1B_impact_dead_silence` | `79..319` | `1.32–5.32` | Hard cut (`f=78`) to front-left-3/4 (`42–48mm`) → bullet punches clean steel hole (cold chips, ZERO spark!) → suspense push-in → **`350 ms` dead silence** → *"Nothing happens."* | `bullet_impact=128`, `hole_punched=132`, `bgm_silence_start=249`, `bgm_resume=270` |
| `2A_cutaway_liquid_zone` | `320..476` | `5.33–7.93` | Smooth glide to front elevation (`39–40mm`); CNC front cutaway opens revealing 65% sloshing pale-amber liquid gasoline + fuel pickup sock + gentle amber liquid highlight | `cutaway_open_start=322`, `cutaway_open_end=366`, `liquid_highlight_peak=408` |
| `2B_vapor_and_cold_bullet` | `477..760` | `7.95–12.67` | Rise slightly (`42–43mm`) highlighting shimmering upper 35% vapor headspace, then slow-mo internal pass of cold lead bullet gliding through & plunging silently with ZERO spark | `vapor_highlight_peak=540`, `bullet_cold_glide=655`, `bullet_plunge_liquid=708` |
| `3_seal_and_gas_leak` | `761..1050` | `12.68–17.50` | Cutaway seals cleanly back to solid steel; front-left-3/4 pullback (`36->32mm`) showing glossy amber gasoline stream arcing onto sunlit concrete pad & expanding wet puddle | `cutaway_close_start=762`, `cutaway_close_end=800`, `leak_stream_start=824`, `puddle_hit=860`, `payoff_settle=940` |

- **QA Hero Frames (`8`):** `(36, 128, 260, 408, 540, 695, 868, 990)`
