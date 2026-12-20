# PRODUCTION CONTRACT — `can-frying-pan-stop-bullet` (Season 3, Episode S3-07)

- **Episode Slug:** `can-frying-pan-stop-bullet`
- **Title:** Can a Cast-Iron Frying Pan Stop a 9mm Bullet? (Brittle High-Carbon Shear & High-Speed Rear Spall Blast)
- **Format:** 9:16 Vertical (`1080×1920` QA / `2160×3840` Native 4K), `60 fps`, **`984` frames (`16.40 s`)**
- **Audio Version:** `v1_cast_iron_pan_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Cloud QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`, `shutter = 0.55`, `compositor_device = 'CPU'`).
- **SSOT:** [`src/pan_contract.py`](src/pan_contract.py) (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA (LOCKED)
1. **Lighting Mode:** **Mode A — Matte Teal Cyclorama Ballistic Studio** (`studio_small_09` 4K `.exr` HDRI IBL gated via `LightPath.Is Camera Ray` to matte teal cyclorama `linear (0.016, 0.210, 0.286)` with smooth studio vignette), contrasting warm `4800K` softbox key light, brushed copper 9mm FMJ kick, and molten-amber sheared metal rims against the deep pebbled seasoned cast iron and cool teal cyclorama.
2. **Hero Signature Money-Shot:** A heavy seasoned black cast-iron frying pan (`~4.5–5.0 mm` physical wall thickness, `HERO_SCALE = 2.0`, dual rounded pouring spouts, contoured upright handle with beveled teardrop hanging hole, bottom helper tab) clamped rigidly upright inside a real steel machinist vise (`machinist_bench_vise.glb`) bolted to a thick warm maple/oak butcher-block ballistic bench, flanked by `pistol_glock_9mm.glb` on a Ransom rest and `high_speed_camera.glb` in deep bokeh. After a tight 90mm Mute-Test macro approach and dramatic front-3/4 establish, an in-place cross-section cutaway inside the SAME skillet exposes granular grey cast iron fracturing rigidly along 45° incandescent amber stress veins (zero ductile bending). Sealing cleanly back to full 360° cast iron, the 9mm punches a razor-clean circular bore straight through the rear wall — glowing molten amber ONLY on the sheared bevel rims — while blasting a sheared circular plug, 36 sharp jagged multi-material cast-iron spall chips, and 48 golden sparks out the back in 60fps slow-mo.
3. **Staged Real 3D Assets (`episodes/can-frying-pan-stop-bullet/assets/`):** `machinist_bench_vise.glb`, `pistol_glock_9mm.glb`, `bullet_9mm_parabellum.glb`, `high_speed_camera.glb`, `optical_bench_tripod.glb`, `studio_flood_light.glb` + 2K PBR (`Metal046B`, `Metal009`, `Wood051`) + 4K `.exr` HDRI (`studio_small_09`).
4. **Exact Locked Verbatim Script (`50 words`, `16.40 s`, `en-US-BrianNeural`, `rate = +0%`, `atempo = 1.000`):**
   - `s1a_bullet_approach (0.08–3.86 s)`: *"A 9mm bullet flies straight at a heavy cast-iron frying pan."*
   - `s1b_thick_illusion (4.02–5.61 s)`: *"It looks thick enough to stop anything."*
   - `s1c_it_isnt (5.82–6.28 s)`: *"It isn't."*
   - `s2a_hard_brittle (6.50–8.38 s)`: *"Cast iron is hard, but it's brittle."*
   - `s2b_cant_bend (8.58–9.99 s)`: *"It can't bend to absorb the hit."*
   - *(EXACT `300 ms` digital BGM silence `0.00000` across `10.10–10.40 s`, `f = 606..624`)*
   - `s3_punch_and_spall (10.42–15.03 s)`: *"The bullet punches a clean hole straight through and blasts sharp iron chips out the back."*
   - *(Clean silent slow-mo spall payoff finale `15.03–16.40 s`, subtitles drop `1.37 s` early)*
5. **Orchestral & Real-Foley Sonic Palette (`FluidSynth` + Real CC0 WAVs):**
   - **Score (`gen_bgm.py`):** D-minor taut marimba + pizzicato strings + dark contrabass/cello + metallic anvil/timpani accents rendered via `FluidR3_GM.sf2`, cached as `audio/samples/bgm_can_frying_pan_stop_bullet.ogg`, enforcing exact `300 ms` (`0.00000`) digital silence across `f = 606..624`.
   - **Foley (`gen_sfx.py`):** 100% real studio WAVs from `assets/sfx_library/` via `studio_sfx_engine` (`0` synth violations), mastered through `master_zackd_mix` (`-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, VO-over-SFX SNR `>= +6.5 dB`).
6. **Diegetic Branding & Subtitles:** ZERO floating 3D plaques and ZERO 2D watermark overlays. In-world 3D **`GOYAL S MO`** cast-iron front vise plaque (`BRAND_FRONT_POS`, Shot 1B) + raised rear cast-iron underside lettering (`BRAND_REAR_POS`, Beat 3), permanently clear of pixel-locked subtitles (`DejaVuSans-Bold.ttf`, `62 px`, `margin_v = 390`, `NDC Y = -0.562`, 1–3 word single-line natural sentence case).

---

## 2. Continuous Ballistic World & Shot Choreography (`1..984` @ `60 fps`)

| Subshot | Frames | Time (s) | Camera & Physical Mechanism | Key Events (`EV`) |
|---|---:|---:|---|---|
| `1A_macro_mute_test` | `1..78` | `0.00–1.30` | `90mm` macro Mute Test tracking spinning 9mm copper FMJ racing toward pebbled black cast-iron face | `pistol_fire=6`, `bullet_whiz=24` |
| `1B_front34_vise_brand` | `79..192` | `1.32–3.20` | Hard cut (`f=78`) to dramatic front-3/4 showing heavy skillet clamped in steel vise, butcher-block bench, `GOYAL S MO` plaque, Glock & approaching 9mm | `vise_reveal=79` |
| `1C_tension_impact_kiss` | `193..384` | `3.22–6.40` | Smooth tension push-in (`56->74mm`) across *"It looks thick enough to stop anything. It isn't."* -> impact spark flash & shockwave ring | `close_approach=240`, `front_impact=350` |
| `2_cutaway_brittle_veins` | `385..612` | `6.42–10.20` | Hard cut (`f=384`) to in-place `Y=0` cross-section cutaway inside the SAME skillet showing granular grey cast iron + glowing orange-amber 45° crystalline stress-fracture veins (zero flex) | `cutaway_enter=385`, `stress_veins_ignite=440`, `shear_crack_peak=540`, `bgm_silence_start=606` |
| `3_rear_punch_spall_cone` | `613..984` | `10.22–16.40` | Hard cut (`f=612`) to 100% sealed rear-3/4 -> `300ms` silence ends (`624`) -> clean circular bore punch-through (`626`) with molten sheared bevel rim ONLY on bore edges + sheared plug + 36 sharp jagged spall chips + 48 golden sparks blasting out rear + heroic pullback | `rear_cut_seal=613`, `bgm_resume=624`, `punch_through=626`, `spall_blast=760`, `spall_scatter=840`, `payoff_hold=902` |

---

## 3. QA Hero Frames (`9`)
`QA_HERO_FRAMES = (38, 128, 285, 354, 465, 565, 650, 790, 930)`
