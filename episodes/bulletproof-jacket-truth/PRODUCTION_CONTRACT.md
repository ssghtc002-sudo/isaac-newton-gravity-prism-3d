# PRODUCTION CONTRACT — `bulletproof-jacket-truth` (V16 Forensic Native-4K Standard)

**Title:** How a Bulletproof Jacket Actually Works (And the Controversial Flaw Companies Hide)  
**Episode Folder:** `episodes/bulletproof-jacket-truth/`  
**Format:** Direct Native 4K (`2160×3840`, `scale=200%`, `60 fps`, `1800` frames, `30.0s`) + `720p 30fps` Draft Preview (`724×1286`, `900` frames, `10 spp`), 16-bit PNG + Blender 5.3.0 linear `AgX` optical compositor, `48 kHz / 320 kbps` stereo audio (`-14.0 LUFS`).

---

## 1. Zero-Clone Episode Creative DNA (V16 Multi-Mode Kelvin Resets)
- **Controversial Viral Angle:** `"Bulletproof"` is a legal myth — they're only *bullet-resistant*. The exact NIJ Level IIIA Kevlar jacket that stops a point-blank `9mm` STILL slams a **`44 mm` (`1.73 in`)** blunt-trauma crater straight into your ribs… AND gets sliced clean through by a **`$5` kitchen/utility knife**! Only a hidden **`10 mm` Silicon-Carbide (`SiC`) ceramic strike plate** stops rifles & blades by intentionally shattering (`Voronoi` fracture cone) into a UHMWPE catcher backer.
- **5 Non-Overlapping Spatial Stages (`X = 0, 20, 40, 60, 80 m`) — Zero Light Leak, 5–6s Kelvin Resets:**
  1. **Stage 1 (`X = 0.0`, Beats 1 & 6 — Mode C Forensic Ballistic Lab):** AmbientCG `Concrete034` 2K PBR concrete walls/floor + Poly Haven `old_military_crate` & `plastic_crate_02` `.gltf` props + charcoal ceiling `#15161a` with `5600K` recessed LED troffers + `aircraft_workshop_01.exr` HDRI reflections + `3000K` warm key rim.
  2. **Stage 2 (`X = 20.0`, Beat 2 — Mode A `@zackdfilms` Teal Cyclorama `#227e92`):** 3-Plane Macro Depth Sandwich (`100mm f/2.0`) with `220+` beveled 3D golden Kevlar aramid splines + progressive mushrooming `9mm FMJ` copper/lead slug + `studio_small_09.exr` reflections.
  3. **Stage 3 (`X = 40.0`, Beat 3 — Mode B High-Key Clinical OR, `p05 >= 0.28`):** Powder-blue OR backdrop (`linear 0.24, 0.50, 0.78`), `6000K` overhead softbox, translucent anatomical ribcage + backlit pulsing heart + `TexWave` `44 mm` BFD shockwave crater + bare white `|← 44 mm →|` caliper (ZERO dark boxes).
  4. **Stage 4 (`X = 60.0`, Beat 4 — Mode D Warm-Mauve Satin Reflective Macro Stage):** Anodized reflective deck (`Metallic 0.46, Rough 0.28`), real CC0 Poly Haven `fish_knife` steel blade plunging into the exact same golden Kevlar weave (right beside the stopped flattened 9mm!) and parting/severing individual 3D fibers cleanly.
  5. **Stage 5 (`X = 80.0`, Beat 5 — High-Speed Climax Range, `0.08x` Slow-Mo + `370ms` BGM Mute):** `5.56mm NATO` green-tip rifle round with cyan vortex rings slams `10 mm SiC` ceramic plate → real baked **`studio_physics.shatter_mesh_voronoi` (`32` beveled shards)** pulverizes the steel tip while the white-cyan UHMWPE backer traps all debris!
- **Hero Signature Money-Shot:** Side-by-side **Knife-vs-Stopped-Bullet Paradox** in Beat 4 directly followed by the **`0.08x` Slow-Mo `5.56mm` Ceramic Voronoi Shatter Explosion** in Beat 5!
- **Diegetic Zero-Plaque Rule:** **ZERO** floating dark 3D plaques anywhere in all 6 beats — only a razor-minimal bare white `|← 44 mm →|` caliper in Beat 3.

---

## 2. Single Source of Truth (`src/jacket_contract.py`)
- `FPS = 60`, `TOTAL_FRAMES = 1800`, `DURATION_S = 30.0`, `AUDIO_VERSION = "v1_bulletproof_jacket_truth"`.
- **Stage 1 Coordinates (Mode C Forensic Lab, `Z = 0.0` floor):**
  - Shooter (MPFB2, faces `+X` via `yaw = +90°`): `SHOOTER_POS = (-1.35, 0.00, 0.00)`
  - Glock 19 Gen 5 (`185×128×34 mm`): `GUN_GRIP_WORLD = (-0.78, 0.00, 1.33)`, `MUZZLE_WORLD = (-0.60, 0.00, 1.38)`
  - Armored Hero Officer (MPFB2, faces `-X` via `yaw = -80°` for front-3/4 camera readability): `OFFICER_POS = (+1.10, 0.00, 0.00)`, `OFFICER_VEST_HIT = (+0.95, 0.00, 1.38)`, `OFFICER_EYES_WORLD = (+1.02, -0.02, 1.62)`, `OFFICER_CROWN_WORLD = (+1.06, 0.00, 1.79)`
- **Exact Beat Frame Windows (`BEATS`) & Key Sonic/Physical Events (`EV`, `±1f` synced):**
  - `beat1 (1..300)`: `1A (1..78)` Glock trigger/muzzle macro (`gun_fire = 58`, `casing_eject = 62`) → `1B (79..192)` Officer anticipation + bullet flight → `1C (193..300)` Chest hit (`vest_hit_9mm = 198`, `officer_recoil_peak = 216`).
  - `beat2 (301..600)`: Teal Kevlar macro (`kevlar_catch_start = 345`, `bullet_mushroom_peak = 465`).
  - `beat3 (601..900)`: Clinical 44mm BFD (`bfd_slam_start = 695`, `rib_crack_peak = 755`).
  - `beat4 (901..1200)`: Satin Knife Paradox (`knife_touch = 965`, `fiber_slice_through = 1040`, `knife_full_exit = 1120`).
  - `beat5 (1201..1530)`: Climax Rifle vs Ceramic (`bgm_silence_start = 1275`, `ceramic_shatter_hit = 1296`, `bgm_resume = 1297`, `uhmwpe_catch_peak = 1390`).
  - `beat6 (1531..1800)`: Lab Survivor Hero (`plate_reveal = 1560`, `loop_whip_start = 1755`).

---

## 3. Strict `1 Agent = 1 Single Focused Task` Crew Assignment
1. `src/jacket_contract.py` + `PRODUCTION_CONTRACT.md` + `config/timeline.json` — Lead Director (SSOT)
2. `src/jacket_materials.py` — Materials & Shaders TD (`cc0_assets.build_pbr_material`, `warm_grade_mpfb_skin`, `TexWave` BFD)
3. `src/lab_env.py` — Environment & Multi-Mode Lighting TD (5 stages + `.exr` HDRIs + CC0 crates)
4. `src/weapons_asset.py` — Weapons & Ballistics TD (Glock 19 Gen 5, 9mm mushrooming slug, CC0 `fish_knife`, 5.56mm + vortex rings)
5. `src/armor_cutaway_asset.py` — Armor, Cutaway & Physics TD (220+ 3D Kevlar splines, anatomical ribcage/heart, `studio_physics` 32-shard Voronoi SiC shatter)
6. `src/characters.py` — Character & Acting Animator (2 distinct 4K MPFB2 actors, AgX skin, catchlit eyes + tear meniscus, recoil & plate-hold acting)
7. `src/cinema_camera.py` + `src/verify_framing.py` — Camera & Ray-Verified Framing QA Director
8. `audio/gen_voice.py` — Neural Voiceover Engineer (`edge-tts` `en-US-BrianNeural`)
9. `audio/gen_subtitles.py` — Pixel-Locked `@zackdfilms` Subtitle Engineer (`NDC Y = -0.565`, sentence case)
10. `audio/gen_sfx.py` — Hybrid CC0/PD + 3-Band Hollywood Foley Designer
11. `audio/gen_bgm.py` — 3-Act Tactical Thriller Score Composer (`370ms` climax silence drop)
12. `audio/generate_audio.py`, `src/build_jacket_scene.py`, `render_on_modal.py`, `README.md` — Master Integrator
