# PRODUCTION CONTRACT — `bulletproof-jacket-v17` (V17 Real-Asset & Native-4K Standard)

- **Title:** How 1 Inch of Armor Stops an AK-47 Bullet
- **Episode Folder:** `episodes/bulletproof-jacket-v17/`
- **Runtime & Format:** `38.0 s` (`2,280 frames @ 60 fps`; `720p 30fps` QA Preview = `1,140` frames, `724×1286`; Direct Native 4K = `2160×3840 @ 60 fps`), `16-bit PNG` + Blender 5.3.0 `AgX` linear `Fog Glow` & 6-blade bokeh, `-14.0 ± 0.15 LUFS` / `AAC 320 kbps @ 48 kHz`.

## 1. Zero-Clone V17 Creative DNA
- **Lighting Mode + `.exr` HDRI:**
  - **Stage 1 (`X = 0.0 m`, Beats 1 & 6):** Mode C Golden-Hour Tactical Range (`sunset_in_the_chalk_quarry` 32-bit `.exr` + low `118°` rim sun + Rembrandt warm key + Poly Haven `stony_dirt_path` PBR + military crates).
  - **Stage 2 (`X = 40.0 m`, Beats 2–5):** Mode A/D Illuminated Living-Chest Armor Cross-Section (`studio_small_09` 32-bit `.exr` + surgical clinical rim lights illuminating the Boron-Carbide ceramic, golden Kevlar splines, Z-Anatomy ribs, and NIH HRA beating heart).
- **Hero Money-Shot:** Live `100,000 fps` X-ray cutaway inside a Golden-Hour Soldier's chest showing a **real NIH HRA beating heart + Z-Anatomy sternum just `25 mm` (`1 inch`) behind an incoming AK-47 round**, followed by baked `36`-shard Voronoi ceramic shatter, `260`-spline `8,000 m/s` golden Kevlar wave net, a **`350 ms` dead-silent heartbeat drop (`f=1183..1204`)** on the `38 mm` sledgehammer trauma bulge, and the **Kitchen Knife vs. Soft Kevlar** twist.
- **Narrative Angle:** `100%` Native US English (`115` words, `en-US-BrianNeural`, `~3.11 wps`), zero floating 3D text plaques (`@zackdfilms` diegetic language + minimal bare laser calipers), pixel-locked natural sentence-case subtitles (`NDC Y = -0.565`).

## 2. Verified V17 Real 3D Asset Stack (`ZERO Boxy bmesh`)
- **Hero Defender:** Blendkit PKO Studio 4K Rigify SWAT/Police Tactical Officer (`b176584e-0412-4876-80b2-1143545e09b6`, `141k` faces, sculpted ballistic vest/pouches/face/eyes; fallback: MPFB2 + MakeHuman real `.mhclo` soldier).
- **Shooter:** Blendkit PKO Studio 4K Rigify Tactical Soldier (`cd70a399-0cc5-4829-85f6-902239bd6bcb`, `152k` faces).
- **Weapons & Twist Props:** Blendkit `AK-47` (`2fc872a8-9b94-48d4-acb7-748991c98b1f`), `9mm Parabellum` (`4f000bdf-e84f-4f94-a880-c105f9ad4560`), `Chef Knife` (`9382faab-cff6-436f-8680-3acf49139fa2`).
- **Living Anatomy:** NIH HuBMAP HRA Male Heart (`3d-vh-m-heart`) & Lungs + Z-Anatomy Thoracic Ribcage/Sternum (`load_zanatomy_part`).

## 3. 11-Agent Single-Task Crew Allocation
1. `src/bpj_contract.py` + `PRODUCTION_CONTRACT.md` — SSOT Contract & Kinematics
2. `src/bpj_materials.py` — V17 PBR & Shaders TD
3. `src/bpj_env.py` — Stage 1 Golden-Hour Range & Stage 2 Living-Chest Studio Lighting
4. `src/hero_armor_weapons_asset.py` — Real Blendkit Weapons, 36-Shard Voronoi Ceramic, 260-Spline Golden Kevlar, Trauma Foam, Real HRA Heart & Z-Anatomy Ribs
5. `src/characters.py` — Real PKO Studio 4K Rigify Defender & Shooter (with MPFB2 fallback), breathing, chest recoil & bullet-pluck acting
6. `src/cinema_camera.py` + `src/verify_framing.py` — Camera Choreography & Ray-Verified Framing QA
7. `audio/gen_voice.py` — Native US `en-US-BrianNeural` Voiceover
8. `audio/gen_subtitles.py` — Pixel-Locked `@zackdfilms` Natural Sentence-Case `.ass`
9. `audio/gen_sfx.py` — Hybrid Acoustic AK-47 / Heartbeat / Ceramic Shatter / Knife Foley (`±1f`)
10. `audio/gen_bgm.py` — 3-Act Dynamic Score with `350 ms` Climax Silence (`f=1183..1204`)
11. `audio/generate_audio.py`, `src/build_bpj_scene.py`, `render_on_modal.py`, `README.md` — Master Integrator
