# PRODUCTION CONTRACT — `can-car-door-stop-bullet` (Season 3 Episode S3-06)

- **Episode Slug:** `can-car-door-stop-bullet`
- **Builder:** `build_cardoor_scene.py`
- **Format:** 9:16 vertical (`1080×1920` QA / `2160×3840` Native 4K), `60 fps`, `1080` frames (`18.00 s`), **ZERO hard cuts** (`HARD_CUT_PRE_FRAMES = ()`)
- **Audio Version:** `v1_car_door_18s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` Cloud GPU), `AgX - Punchy`, CPU optical compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`, `shutter = 0.48`, `Lens Distortion = 0.0`).
- **SSOT:** [`src/cardoor_contract.py`](src/cardoor_contract.py) (zero `bpy`, shared by 3D, audio, subtitles, and 9:16 framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Outdoor Sunlit Desert Scrapyard** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.9°` golden desert sun + cool sky shadow fill & warm sand bounce, invisible to glossy/transmission).
2. **Continuous Single-World Set & Real Assets (`assets/`):**
   - `128×128` sculpted desert dirt/gravel proving lane (`dirt_floor`, `aerial_rocks_04` 2K PBR) dressed with real GLB props (`desert_boulder_rock.glb`, `concrete_blast_barrier.glb`, `range_steel_barrel_01.glb`, corrugated scrapyard wall).
   - **Station 1 (`X = 0.000..0.145 m`):** Weathered metallic crimson sedan car door mounted in a bolted steel H-frame test rig beside a coaxially mounted real `pistol_glock_9mm.glb` and real `bullet_9mm_parabellum.glb`. CNC cutaway retracts smoothly at `f = 165..245` to expose the hollow interior air cavity, two ultra-thin stamped steel sheets (`1.6–2.4 mm`), lowered tempered window glass, steel scissor regulator track, and detailed ribbed electric window motor.
   - **Station 2 (`X = 2.04..2.58 m`):** Open-hood front sedan chassis clip standing immediately right in the SAME proving lane, exposing a detailed sand-cast iron 90° V8 engine block (ribbed cylinder banks, freeze plugs, finned valve covers, 8-runner aluminum intake manifold, exhaust headers, front pulleys, rubber serpentine belt, and steel catch crossmember).
3. **Hero Money-Shot:** Second 9mm slams into the massive cast-iron V8 engine block at `f = 942` (immediately following `300 ms` digital BGM silence `f = 927..945`), flattens violently into a mushroomed copper-lead coin (`2.15×` dia, `0.28×` len) in a radial fan of AgX amber-gold sparks, and drops dead onto the steel crossmember while the V8 block holds rock-solid with only a tiny silver gouge.
4. **In-World Branding (`GOYAL S MO`, ZERO 2D Overlay):** Neutral matte charcoal steel plates with 3D extruded ivory stencil letters bolted physically onto the door proving stand (`DOOR_BRAND_POS`) and engine bay test bar (`ENGINE_BRAND_POS`), verified unclipped inside `|NDC X| <= 0.82`.
5. **Exact Locked Verbatim Script (`56 words`, `18.00 s`, `en-US-BrianNeural`, `rate = +0%`, `atempo = 1.000`):**
   - `b1a_hook_hit (0.08–2.07 s)`: *"A 9mm bullet hits a car door."*
   - `b1b_myth_bust (2.22–5.06 s)`: *"Most people think the steel door will stop it. It won't."*
   - `b2a_hollow_inside (5.25–10.37 s)`: *"Inside, a car door is mostly empty air, just two thin sheets of metal and a window motor."*
   - `b2b_punch_through (10.55–12.73 s)`: *"The bullet punches straight through both sides."*
   - `b3_engine_block (13.30–16.50 s)`: *"Only one part of a car stops bullets: the solid engine block."*
6. **Sonic Palette (`FluidR3_GM.sf2` + 100% Real Studio Foley):**
   - **Score (`gen_bgm.py`):** Gritty desert percussion (taiko/toms/dry rim) + driving D-minor cello ostinato + low brass trombones/horns → **EXACT `300 ms` digital silence (`0.00000`)** across `f = 927..945` (`15.450..15.750 s`) → massive rock-solid D5 iron brass/timpani payoff.
   - **Foley (`gen_sfx.py`):** 100% real WAVs from `assets/sfx_library/` via `studio_sfx_engine` (`0` synth violations), Voiceover-First broadcast master (`-14.00 LUFS`, `TP = -3.21 dBFS`, `VO-over-SFX SNR = +18.46 dB`).

---

## 2. Continuous One-Take Choreography (`1..1080` @ `60 fps`)

| Beat | Frames | Time (s) | Action & Visual Mechanism | Key `EV` |
|---|---:|---:|---|---|
| `1A_macro_approach` | `1..78` | `0.00–1.30` | Glock fires (`f=14`); `66–76mm` macro tracks spinning 9mm streaking toward weathered crimson car door skin | `gun_fire=14`, `bullet_whiz=32`, `door_outer_hit=78` |
| `1B_impact_cutaway` | `79..305` | `1.32–5.08` | Front-3/4 outer skin impact sparks + full door & `GOYAL S MO` rig; CNC cutaway glides open (`f=165..245`) exposing hollow cavity as bullet punches outer sheet | `cutaway_start=165`, `cutaway_open=245`, `outer_punch=288` |
| `2A_hollow_cavity` | `306..630` | `5.10–10.50` | Macro side-3/4 tracks bullet zipping effortlessly through empty air while thin outer/inner sheets and ribbed electric window motor highlight sequentially | `cavity_glide=420`, `motor_highlight=585` |
| `2B_exit_punch` | `631..765` | `10.52–12.75` | Bullet blows clean ragged exit hole through thin inner steel panel with outward peeled steel petals & bright AgX spark spray | `door_inner_exit=675` |
| `3_engine_block_stop` | `766..1080` | `12.77–18.00` | Continuous world glide to open-hood front car clip; 2nd 9mm slams cast-iron V8 block after `300 ms` BGM silence, flattens into mushroom coin + sparks, drops dead on crossmember | `pan_to_engine=775`, `engine_shot_fire=885`, `bgm_silence_start=927`, `engine_impact=942`, `bgm_resume=945`, `coin_bounce=1018` |

---

## 3. QA Hero Frames (`10`)
`QA_HERO_FRAMES = (24, 62, 92, 265, 445, 595, 695, 835, 948, 1045)`
