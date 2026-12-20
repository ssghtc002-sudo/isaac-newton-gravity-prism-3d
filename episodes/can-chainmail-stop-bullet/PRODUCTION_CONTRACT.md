# PRODUCTION CONTRACT — `can-chainmail-stop-bullet` (Season 3 Episode S3-08)

- **Episode Slug:** `can-chainmail-stop-bullet`
- **Builder:** `build_chainmail_scene.py` (`Blender 5.3.0` Cycles + `AgX - Punchy`, `compositor_device = 'CPU'`)
- **Format:** 9:16 Vertical (`1080×1920` QA / `2160×3840` Native 4K), `60 fps`, **`1080` frames (`18.00 s`)**
- **Audio Version:** `v1_chainmail_bullet_18s`
- **SSOT:** [`src/chainmail_contract.py`](src/chainmail_contract.py) (zero-`bpy`, shared across 3D, audio, subtitles, and framing QA)

---

## 1. Zero-Clone Creative DNA (LOCKED)
1. **Lighting Mode:** **Mode D — Dramatic Forge / Torchlit Armory Macro** (`kloppenheim_06_puresky` 4K `.exr` HDRI dimmed for cool blue-slate steel reflections + warm `2400K` forge/lantern directional rim lights + amber rear ballistic-gel backlight vs deep moody armory stone shadows — crystal-clear hero exposure from Frame 1).
2. **Hero Set & Assets:**
   - Collision-free **European 4-in-1 interlocking riveted steel chainmail** (`14.4 mm` OD, `2.0 mm` 14-gauge steel wire, `±30°` alternating row tilt, hammered overlap lugs + domed steel rivet pins on the hero `5×5` macro patch, plus ultra-smooth split-capable `Hero_Ring_A` & `Hero_Ring_B` with dual shearing steel rivet halves).
   - **Translucent amber-gold 10% ordnance ballistic gel torso block** (`Transmission 0.94`, `IOR 1.385`, warm honey `VolumeAbsorption`, `LightPath.Is Shadow Ray -> Transparent BSDF`, animated temporary cavitation tunnel — zero human gore, zero milky blowout).
   - **Heavy turned oak armor stand** & curved **forged steel gorget collar** (`Z = +0.168..+0.242 m`) physically engraved with neutral matte **`GOYAL S MO`** (100% in-world 3D, permanently clear of subtitles).
   - Real staged GLB assets copied into `assets/`: `bullet_9mm_parabellum.glb`, `pistol_glock_9mm.glb` + precision fullered medieval steel broadsword (`Hero_Fullered_Broadsword`).
   - Real 2K PBR maps via `cc0_assets.build_pbr_material`: `Metal009`, `Metal046B`, `Wood051`, `Rock035`.
3. **Exact Locked Verbatim Script (`52 words`, `en-US-BrianNeural`, `rate = +0%`, `atempo = 1.000`):**
   - `b1a_hook_slam (0.08–2.95 s)`: *"A 9mm bullet slams into steel chainmail."*
   - `b1b_blade_stop (3.18–5.51 s)`: *"Thousands of locked rings can stop a sharp blade."*
   - `b1c_blade_spread (5.78–8.80 s)`: *"Against a blade, the rings spread the force across the whole shirt."*
   - `b2_bullet_two_rings (9.08–11.94 s)`: *"Against a bullet, all the force hits just two tiny rings."*
   - `b3_rivets_snap_through (12.34–16.00 s)`: *"The rivets snap, the rings split open, and the bullet slips straight through."* *(+ `2.00 s` clean slow-mo gel cavitation & gorget payoff outro)*
4. **Sonic Palette (`FluidSynth` `/usr/share/sounds/sf2/FluidR3_GM.sf2` + 100% Real CC0 Foley):**
   - **BGM (`gen_bgm.py`):** D-minor dark orchestral viola + deep taiko/timpani war drums + crystalline glockenspiel/tubular-bell metallic accents, cached as `audio/samples/bgm_can_chainmail_stop_bullet.ogg`, with **exact `300 ms` digital silence (`0.00000`) across `f = 720..738` (`12.000..12.300 s`)** right as the steel rivets shear.
   - **Foley (`gen_sfx.py`):** 100% real studio WAVs from `assets/sfx_library/` via `studio_sfx_engine` (`0` synth violations), mastered with `master_zackd_mix` (`-14.00 LUFS`, `TP <= -1.5 dBFS`, VO-over-SFX SNR `>= +6.5 dB`).
5. **Pixel-Locked Subtitles:** Natural sentence case, 1–4 word single-line cards (`DejaVuSans-Bold.ttf`, `62 px`, `margin_v = 390`, `Y = 1470–1540 px`, zero dangling prepositions, drops `2.0 s` before end).

---

## 2. Single-Scene Continuous World & 6-Subshot Choreography (`1..1080` @ `60 fps`)

| Subshot | Frames | Time (s) | Lens / Framing | Physical Mechanism & Key `EV` |
|---|---:|---:|---|---|
| `1A_macro_mute_hook` | `1..78` | `0.00–1.30` | `90→95 mm`, `f/8.0` | Macro Mute Test on gleaming riveted chainmail rings rippling as 9mm copper FMJ approaches (`hook_whiz=14`, `hook_ring_ripple=52`) |
| `1B_armory_establish` | `79..192` | `1.32–3.20` | `44→46 mm`, `f/7.1` | Front-3/4 armory reveal of draped mail shirt, amber ballistic gel torso, oak stand, matte `GOYAL S MO` steel gorget & broadsword poise (`blade_draw=140`) |
| `1C_blade_spread_wave` | `193..534` | `3.22–8.90` | `45→43 mm`, `f/7.1` | Fullered steel broadsword slashes across chainmail (`blade_strike=228`, sparks!) → glowing cyan force-distribution wave ripples radially across dozens of interlocked rings (`cyan_wave_start=365`, `cyan_wave_peak=450`), deflecting blade cleanly |
| `2A_bullet_slam_pivot` | `535..606` | `8.92–10.10` | `48→54 mm`, `f/8.0` | Same armory pivot: Glock 9mm fires (`pistol_fire=552`) → 9mm slams dead-center into hero riveted mail patch (`bullet_mail_slam=588`) |
| `2B_xray_two_rings_snap` | `607..852` | `10.12–14.20` | `92→98 mm`, `f/11.0` | Extreme macro X-ray: molten amber-red stress concentrates EXCLUSIVELY on 2 central riveted rings (`xray_stress_focus=630`, `stress_max_glow=708`) → `300 ms` silence (`720..738`) → rivets shear off with sparks (`rivet_snap=740`) → both rings pry wide open (`rings_pry_open=790`, `rings_split_wide=835`) |
| `3_bullet_gel_penetration` | `853..1080` | `14.22–18.00` | `50→42 mm`, `f/7.1` | 9mm slips straight through torn 2-ring opening (`bullet_slip_through=870`), tunneling cleanly into translucent amber ballistic gel (`gel_entry=890`, `gel_cavitation_peak=960`) → smooth pullback revealing torn mail, gel cavity & `GOYAL S MO` gorget (`payoff_settle=1020`) |

---

## 3. Hero QA Frames (`8`)
`QA_HERO_FRAMES = (36, 135, 265, 435, 588, 695, 772, 995)`
