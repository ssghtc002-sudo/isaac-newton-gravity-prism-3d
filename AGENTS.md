# AGENTS.md — 3D Science & Action Short Playbook (V16 `@zackdfilms` Forensic Native-4K Standard)

Mandatory creative & engineering rules reverse-engineered from **10 `@zackdfilms` viral Shorts (`~68M` views; 30 native `1080×1920` HD frames + storyboards)** across Medical/OR, Hard-Surface Macro, Biology, Appliances, Vehicle POV, Architectural Crowds/Fire, Ballistics, Insect Macro, Historical Gadgets, and Character Drama — hardened across **Episodes #1–#17**. Follow V16 from Frame 1. *(Keep `AGENTS.md < 23.5 KB` so `<user_rules>` injects 100% with zero truncation.)*

---

## 0. Research-First, Creative DNA, 3-Shot Hook & 9:16 Camera Grammar
- **Deep Research & CC0 Asset Discovery First (ZERO Code/Script/3D Before Research)**:
  1. **Verified Science & History**: Confirm exact real-world physics, dimensions, failure chains, and dates — zero myths or guessed mechanisms.
  2. **Authentic Visual Blueprint & CC0 Asset Search (`src/cc0_assets.py`)**: Research real sub-parts, markings, and uniforms, AND query real CC0 `.exr` HDRIs, 2K/4K PBR maps, and 3D `.gltf`/`.glb` props (`python3 src/cc0_assets.py search --type hdris|textures|models --query "..."` + NIH 3D / NASA 3D / Khronos `.glb`s) so scenes use real studio assets instead of boxy `bmesh` primitives.
  3. **Surprising Insight**: Distill the #1 counter-intuitive fact driving the `0–3s` hook, `12s` re-hook, and Signature Money-Shot.
- **Zero-Clone Creative DNA (`PRODUCTION_CONTRACT.md`)**: Never reuse camera paths, palettes, sets, grooves, or hook phrasing. Lock per episode: (1) **Lighting Mode (A–D) + Real `.exr` HDRI**, (2) topic-specific **Hero Signature Money-Shot** (bullet-ride, backlit arterial cutaway, `TexWave` surface contour, 3-Cybertruck pressure stack, curved-Earth diorama, feathered cloth peephole), (3) **narrative angle**, and (4) **sonic palette**.
- **Retention Script (`85–125 words` / `30s`, `~2.8–3.3 wps`)**:
  - **In-Medias-Res Hook (`0–3s`)**: Start inside shock/premise (`"At 35,000 feet, he yanks..."`, `"A piece of your skull..."`) — zero intros.
  - **Show, Don't Tell + 12s Re-Hook**: Visuals carry shock while voice reveals physics; pivot at `10–15s` (`"Now what if..."`, `"But in 2023..."`) in 8–12 word beats (`2nd-person "you"` explainers; `3rd-person past` true events).
  - **Seamless Loop (`28–30s → 0s`)**: Final line flows grammatically straight back into Sentence 1.
- **Mandatory 3-Shot Rapid Beat-1 Hook (`f=1..300`, `0–5s`) & Variable Cadence (`cinema_camera.py`)**:
  - **Beat-1 3-Shot Hook**: Never hold one static 5s opener — split into **`1A (0.0–1.3s)`** tactile macro Frame-1 Mute Test (`65–105mm, f/1.8–2.2`) → **`1B (1.3–3.2s)`** front-3/4 human strain/reaction reveal (crown `NDC Y <= 0.88`, hands `NDC Y >= -0.50`) → **`1C (3.2–5.0s)`** locked-physics climax or cutaway/X-ray dive.
  - **3-Speed Cadence (`~1.4–2.0s` ASL)**: Rapid **`1.0–1.5s` setup cuts** → **`3.5–5.0s` sustained hypnotic climax** (ECU push-in, evolving cavity, rising crane) → **`1.5–2.0s` payoff**.
  - **5–6s Resets & Motivated Transitions**: Shift Kelvin/set every `5–6s` or ping-pong `0.03mm` macro ↔ human witness; bridge `>10⁶×` jumps via optical iris tunnels, momentum/wall-corner wipes, architectural match-cuts, or monitor push-ins.
- **9:16 Framing, Motion Blur & Chromatic Discipline**:
  - **1st-Person 3-Tier Stack (`18–22mm`)**: Gauges/horizon (top) + gripping hands/controls (mid) + pedals/feet (bottom) + `20°–45°` G-force Dutch rolls.
  - **3-Plane Macro Depth Sandwich (`85–120mm, f/1.4–f/2.4`)**: Blurred foreground anchor (`5–12cm`) → sharp hero at `NDC Y ≈ 0.0` (`-0.24..+0.60`) → clean complementary backdrop (`35°–50°` diagonals).
  - **Specialty Angles**: `55%`-Occluded OTS Macro (`65–85mm, f/2.0`), Floor-Skimming Worm's-Eye Two-Shot (`20–24mm, Z≈0.14m, f/6.3–8.0`), Low Bumper Telephoto (`100–135mm, f/2.8–4.0`), Rising Crane (`35°→55°`), Miniature-Curved Earth Diorama (`24–28mm` + `1.018×` Fresnel shell).
  - **Motion Blur & CA**: Cycles `use_motion_blur = True` (`shutter = 0.35–0.50`; **`0.55–0.65`** projectile rides/limbs/wheels); `0.08x` impact slow-mo; spring-damped shake; strict **180° Axis**. Clamp `Lens Distortion` dispersion **`<= 0.002` (`0.0` preferred)** on faces/eyes/clinical shots (zero yellow-green sclera fringing); reserve `0.004–0.008` + `Glare(FOG_GLOW)` for wide-action/nocturnal/vehicle shots.
- **4 Verified Lighting Modes + Mandatory 32-Bit `.exr` HDRI IBL (`*_env.py` + `cc0_assets.apply_hdri_world`)**:
  - **Real `.exr` Reflections Everywhere**: Always light metals, eyes, glass, and wet organs with a real Poly Haven 32-bit `.exr` HDRI (`studio_small_09`, `hospital_room_2`, `kloppenheim_06_puresky`) via `apply_hdri_world(..., camera_bg_linear=...)` so subjects get rich studio/sky specular reflections even against solid cycloramas!
  - **Mode A — Teal Studio Cyclorama**: Matte teal (`#227e92`, linear `(0.016, 0.210, 0.286)`) or radial cyan (`#479fb5 → #a7ccc4` / `#70b5c9`) vs warm hero tones. For vivid cyan outdoor skies (`#37edfd`), gate World via `LightPath.Is Camera Ray` while keeping neutral/warm `.exr` HDRI IBL on subjects.
  - **Mode B — High-Key Clinical OR**: Zero crushed blacks — **`p50 = 0.62–0.72, p05 >= 0.28`**. `hospital_room_2` `.exr` IBL + overhead `1.5–2.0m` `6000K` softbox + powder-blue backdrop (`linear (0.24, 0.50, 0.78)`) + `8000K` cool fill + tight cavity AO.
  - **Mode C — Grounded Architectural / Outdoor (Warm-Inside / Cool-Outside)**: Real `.exr` sky (`6000–8000K`) + crisp `0.6°–1.2°` sun mullion shadows vs warm practicals (`2600–3400K`), **`5600K` recessed LED troffers** (`Strength 8–14`) in charcoal ceilings (`#15161a`), **`2.5–3.5×` bright doorways**, and real exterior clouds/skyline/trees behind glass (never empty voids).
  - **Mode D — Nocturnal Practical / Satin Macro Stage / True Space**: `2000–2200K` micro-practical (`Radius 0.015–0.025m`) vs teal-navy shadows (`sRGB 6,9,20`); warm-mauve **satin reflective macro stage** (`Metallic 0.40–0.55, Roughness 0.25–0.34`); or **`#020202` pitch-black space (`p05 < 2`)** + `1.018×` Fresnel atmosphere.
  - **Contact & Gaze**: Tight contact/AO shadows under every boot, leg, fiber, and hand; shift target impact tile/surface **`+8–12%` warmer/brighter**.

---

## 1. Real CC0 3D Assets, 2K/4K PBR Maps, BSDF Library & Physical Destruction (`src/cc0_assets.py`)
- **Asset-First Geometry (`cc0_assets.load_polyhaven_model` / `import_3d_asset`) + Multi-Part Cutaways**:
  - **Real 3D Models Before `bmesh`**: Always import real CC0 `.gltf`/`.glb`/`.stl` furniture, tools, vehicles, cameras, and NIH 3D / Z-Anatomy medical bones/organs (`target_max_dim_m=...`, `ground_z0=True`) instead of hand-coding boxy `bmesh` approximations; reserve custom `bmesh` strictly for articulated cutaway mechanisms, fasteners, knurling, micro-engravings (`"SUR..."`, `"GOVERNMENT MODEL"`), bevels (`0.0005–0.003m, segments=2–3`), and **`50–250+` beveled 3D curve splines (`0.4–1.0mm`)** for Kevlar/frays/capillaries/stitches (NEVER flat alpha cards).
- **Real 2K/4K Box-Projected PBR Maps (`cc0_assets.build_pbr_material`) + `@zackdfilms` BSDF Library**:
  - **Real Image PBR First**: Load real 2K/4K CC0 Albedo + Roughness + OpenGL Normal + AO/Metallic maps (`fetch_polyhaven_pbr` / `fetch_ambientcg_pbr` with `box_projection=True, box_blend=0.25` for zero UV stretching on cutaways/walls) for asphalt, concrete, wood, leather, brushed steel, plaster, and fabric; combine with procedural breakup for specialized shaders:
  - **VDI-30 Pebbled Plastic**: `IOR 1.49, Rough 0.30–0.52, Coat 0.08`, Object `Noise(450–750, Detail 9)` + `Voronoi Smooth F1(1100)` → `Bump(Dist 0.0005m, Str 0.06–0.45)`.
  - **Textiles & Leather**: 1000D weave (`1.8mm, Rough 0.78, Sheen 0.40`); denim twill (`Scale 550, Rough 0.72–0.92, Sheen 0.35` + crease normals); ribbed knit (dual-freq `Wave`, `Rough 0.86–0.95, Sheen 0.45–0.55`); pebbled leather (`Voronoi F1 350–500, Rough 0.44–0.68`); worn vinyl/cabinets (`Pointiness + Noise`).
  - **Metals, Clearcoat & Mercury**: Champagne gold `(0.95, 0.76, 0.42), Metallic 1.0, Rough 0.10–0.24`; Anisotropic/blued steel `Metallic 0.88–0.98, Rough 0.09–0.36, Anisotropic 0.45–0.65` (`Coat 0.20` angled for dark/sky split); Automotive clearcoat `Metallic 0.55–0.70, Rough 0.22–0.28, Coat 1.0, Coat Rough 0.03–0.06, IOR 1.55`; patent lacquer (`Rough 0.05–0.16, Coat 0.90–1.0`) vs matte canvas (`0.85`); Liquid mercury `(0.92, 0.94, 0.96), Metallic 1.0, Rough 0.015–0.035` oblate beads (`Z-scale 0.65`) on dark wood (`albedo < 0.15`).
  - **Clinical Tissue, Bone, Wet Coat, Bio-Gel & Asphalt**: Subcutaneous fascia `(0.44, 0.14, 0.18), SSS 0.20, Rough 0.38–0.50, Coat 0.18` + 3D vessels (**ZERO glossy blood pools**); Porous bone `(0.56, 0.54, 0.49), Rough 0.50–0.62, SSS 0.10–0.15, Bump 0.04`; Wet organs/chitin/food `SSS 0.20–0.75, Coat 0.65–0.85, Coat Rough 0.06–0.12, Coat IOR 1.38–1.56` vs dry crust/bone (`0.78–0.90`); Bio-Gel `Normal.Z > 0.85` frosted top (`0.22–0.28`) vs glassy walls (`0.04–0.07, IOR 1.36`, shadow bypass) + `Principled Volume` + filaments; Asphalt `0.48` tire lanes vs `0.72` shoulders + aggregate bump.
- **4 Physical Destruction Modes**: (1) **Progressive Hero Deformation** (mushrooming/scratches across hits), (2) **Sheet-Metal Puncture** (outward jagged petaled exit flanges), (3) **Drywall/Ceiling Burst** (torn mineral flaps + shadowed gypsum dust from scorched craters), (4) **Concrete/Masonry Shatter** (`25–40` beveled rigid-body shards under shallow DOF).

---

## 2. Photoreal Eyes, AgX Warm Skin, MPFB2 Rig Audits & Acting (`src/mpfb_characters.py`)
- **Photoreal Eyes & Tear Meniscus**:
  - `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False` (`caustics_refractive = False`); `node.node_tree = node.node_tree.copy()` per actor.
  - Warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24, InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission via `InnerOuterLayerColorSwitch` (pupil `0.0`; shadow-side eye dimmer than key-side).
  - Outer cornea: Camera-ray front-facing `LayerWeight(Fresnel, 0.34)` mixing `Transparent` + `Glossy(Roughness=0.014)` (`Backfacing`/non-camera → `Transparent`).
  - Add **`0.8mm` lower-lid tear meniscus** (`IOR 1.333, Rough 0.02`) on ECUs + `0.42m` `AREA` catchlight (`52 W` day / `62 W` night, `diffuse_factor = 0.11–0.28, specular_factor = 1.75–1.80`) or LED troffer glints.
- **Mandatory AgX Warm Skin Grading & Micro-Hair**:
  - Raw MPFB2 4K `ENHANCED_SSS` skin looks chalky under `AgX`: walk copied `Principled BSDF` groups (`warm_grade_mpfb_skin`) and insert **`ShaderNodeGamma(1.16) → ShaderNodeHueSaturation(Hue=0.495, Sat=1.16, Val=0.84)`** on `Base Color` (`Roughness = 0.44, Specular IOR Level = 0.42`), preserving 4K pores/lips/brows.
  - Skin `SSS Weight 0.22–0.35` (`Random Walk (Skin), Radius (1.0, 0.35, 0.20)`), boosted to **`0.50–0.85`** on backlit ears/fingertips (`Radius (1.0, 0.22, 0.12)`). Add **3D eyebrow hair cards** (medial upward fan), `1–2mm` scalp stubble/body hair on macro skin, pores, rig-driven forehead/glabella wrinkles, and optional pallor shadow-tint drivers.
- **MPFB2 Rest-Facing (`-Y`), Zero A-Pose, Gear Clearance & Ensemble Panic**:
  - **Rest-Facing**: MPFB2 spawns facing **`-Y`** (`yaw=0° → -Y`, `yaw=180° → +Y`, `yaw=-90° → -X`) — verify forward normal vs controls/doors so crew NEVER face backward.
  - **Zero A-Pose & Clean Shrink**: Keyframe clavicle-coupled arms (`apply_arm_with_clavicle`) + lowercase hand keys (`apply_hand_gesture(..., hand.lower())`) on every frame; include `upperarm`/`lowerarm` (stop before `wrist`/`hand`/`neck`) in `UnderClothes_Shrink (-0.011)` before `ARMATURE`; set `use_connect = False` strictly in `EDIT` mode (`edit_bones`).
  - **Gear & Headroom**: Offset collars, harnesses (`-8°` chest tilt), helmets, and boom mics outside skin (`boom mic Z < eye Z`, crown/helmet `NDC Y <= 0.88`).
  - **Somatic Acting & Witness**: Breathing, asymmetric blinks (`3f/5f` every `2.5–4s`), **eye saccades leading head turns by `4–6f`**, kinetic-chain recoil (`hand → shoulder → torso → head`), `-5.0°` `orbicularis03`, `jaw <= 14.0°` (speech `8.5°–9.5°`, shock `10.5°–13.5°`) with `jaw_calm` smile attenuation. Stage a **reacting secondary co-passenger/witness** in human emergencies + ECU terror reaction (`f/1.8–2.2`).
  - **Wardrobe**: Distinct silhouette/palette per actor; closed-neck civilian wear (`mindfront_lusekofta.mhclo` + `mindfront_male_trousers_2.mhclo` + `toigo_ankle_boots_male.mhclo`, never `elvs_male_boho_top1.mhclo`).

---

## 3. Diegetic Visual Storytelling & Pixel-Locked `@zackdfilms` Subtitles
- **Default = ZERO Floating 3D Text Plaques**:
  - Show invisible physics via **6 Diegetic Languages**: (1) **In-World Mesh Highlight Pulses** (`0.8–1.5s, Emission 0.8–1.8`), (2) **Removed-Cover & Solid Laminated Cutaways** (`Solidify + Bevel`, `4–8mm` walls) or soft peepholes, (3) **Surface Wave Contours (`TexWave`) & Internal Vascular/Nerve Splines** (`Emission 4.5–6.0` in backlit SSS + feathered grid), (4) **Diegetic Hazard-Pool Lamps** (crimson/cyan tucked inside mechanisms), (5) **Minimal Quantifiers ONLY When Needed** (`1.5–2mm` pastel arrows `Emission 1.8–2.5`, bare calipers `|← 0.03 mm →|`, tabular odometers, single crimson angle), (6) **In-World 3D Scale/Time Props** (3 stacked Cybertrucks = `20,000 lbs`, salt crystal, 3D calendar, CCTV monitor).
  - **Obsidian Plaque Fallback (ONLY When Explicitly Requested on `f/7.5+` Blueprint Cuts)**: Beats 1, 4, Climax/Panic, and Beat 6 stay **100% plaque-free**. Fallback spec: chamfered obsidian (`Base (0.008, 0.012, 0.020), Rough 0.45, visible_shadow = False`), `|N.z| > 0.85` metallic text (`Emission 1.35–2.10`), `char_h_ndc >= 0.032–0.042`, `DejaVuSans-Bold.ttf` (`·₁₂²−×→εΦρ`), `focus_dist ± 0.15m` at `fstop >= 7.5, NDC Y >= -0.45`.
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920` lock **`Y = 1470–1540 px`** (`center ≈ 1502–1505 px` = **`NDC Y = -0.560..-0.568`**), cap **`56–70 px` (`2.9%–3.65% H`)**; **Natural Sentence Case / Lowercase** (NEVER ALL-CAPS), `DejaVuSans-Bold.ttf`, **`1–4` word single-line chunks**, `#FFFFFF` fill + `3–4 px` `#000000` outline + tight shadow, **ZERO box / multi-color clutter**; drop **`1.0s` early** on silent finales.

---

## 4. Cutaways, Volumetric VFX, Shadow Bypass & Blender 5.3 Traps
- **100% Local-Space Shaders**: Bind `ScanZ`, `BurnZ`, `TexWave`, peepholes, bump, and plasma to `TexCoord.Object` on the prop's local root Empty (NEVER World `Geometry.Position`).
- **Cutaway Hierarchy**: (1) **Solid Laminated (`Solidify + Bevel`)** / cover removal, (2) **Soft-Feathered Peephole** (Empty distance → `MapRange(Smoothstep)` → `MixShader(Transparent, Principled)`), (3) **Hollow Fresnel X-Ray (Skeleton/Fuselage Only)**: clothes/hair/eyes/teeth 100% transparent; shell = `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.8))`; enclosed glass `<= 0.24` (`front_glass <= 0.14`); X-ray = `0.0` on Beat 6 finale.
- **Trails, Fire, Vapor & Shadow Bypass**: Morph hollow cyan vortex tori (`<0.6m`, nearest `0.25–0.45m` bokeh) into ribbed slipstream streaks (`>1.5m`); **3-Layer Fire** = 3D displaced blackbody flames + low-density backlit `Principled Volume` smoke + `0.5`-shutter ember streaks; **Toxic/Steam Vapor** = desaturated sage (`Sat <= 22%`, `#89aa89`, never neon green); open cones (`end_fill_type="NOTHING"`). Route **`LightPath.Is Shadow Ray -> Transparent BSDF`** on glass (`Transmission > 0.5`), grates, bio-gel walls, and X-ray shells.
- **Blender 5.3 Traps**: Index `ShaderNodeMix` sockets from `node.inputs[2:]` (`[2],[3]` FLOAT; `[6],[7]` RGBA — NEVER `[s for s in node.inputs if s.type == "VALUE"]`); append `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`); use `iter_action_fcurves()` for Slotted Actions; `cycles.transparent_max_bounces >= 16`.

---

## 5. Pure-Python `*_contract.py` SSOT, Handoffs & Ray-Verified Framing QA
- **Pure-Python SSOT (`src/<slug>_contract.py` + `PRODUCTION_CONTRACT.md`)**: Centralize `FPS = 60, TOTAL_FRAMES = 1800, AUDIO_VERSION, BEATS, EV` (frame-accurate physical/sonic milestones synced `±1f` to audio), world coords, and deterministic kinematics (`handle_grip_world_at(f)`, `door_swing_deg_at(f)`, `actor_eyes_world_at(f)`) in a zero-`bpy` module shared across all 3D, audio, and QA files.
- **World-Space Handoffs**: Unparent transferring props/debris into World Space on exact evaluated trajectories (`0.000mm` error) + `CONSTANT` hide when exited; sample IK/FK at `step=5` + `1–3f` impact windows (`~450–550` keys, build `< 75s`).
- **8-Corner & Ray-Cast QA (`src/verify_framing.py` — `< 0.2s`, 100% PASSED)**: Verify in pure Python across every beat/sub-shot: (1) hero/eyes in `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown/helmet `NDC Y <= 0.88`; (2) all **8 bounding corners** of multi-prop stacks inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= 0.72`; (3) **3D camera-to-hero ray-plane clearance** (`_ray_y_at_x`) through doorways/windows/cutouts so walls/fuselage never block subjects.

---

## 6. Modular 5-File Audio, Hybrid CC0 + 3-Layer Foley & Dynamic BGM (`audio/`)
- **5-File Modular Split**: `gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py`, orchestrated by `generate_audio.py --rebuild-all` → `audio/output/master_audio.wav` + `voice_manifest.json` + `subtitles/subtitles.ass`.
- **Neural Voiceover (`edge-tts` — `gen_voice.py`)**: `en-US-BrianNeural` (or period accent); NEVER hard-slice (`[:max_samples]`) — use comma phrasing + `atempo <= 1.12x` + **`120–220ms` pre-twist silence** (`+4%` escalation, `-5%` reveal) + EQ (`+2 dB @ 120 Hz`, `+2.5 dB @ 3.2 kHz`, de-ess).
- **Hybrid CC0/PD + 3-Layer Foley (`gen_sfx.py`)**: Layer real **CC0/Public-Domain transient WAVs** (`audio/samples/`: gunshots, plunges, clanks, braams) with procedural physics across **Sub (`40–80 Hz`)**, **Mid (`200 Hz–2 kHz`)**, and **High (`4–12 kHz`)** synced **`±1f` (`16 ms`)** to `EV`, plus whip-pan whooshes, stereo-panned debris, and a continuous **Room Tone Bed**.
- **3-Act BGM & Climax Mute (`gen_bgm.py`)**: Beat 1–2 pulse/drone → Beat 3–5 rising tension → **`250–400 ms` total BGM mute (`EV["bgm_silence_start"]..EV["bgm_resume"]`)** at peak impact → Beat 6 resolution swell. Master `48 kHz` stereo, vocal-pocket EQ (`250–3500 Hz`), `-9.5 dB` sidechain ducking, **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBFS`**, **`AAC 320k @ 48 kHz`**.

---

## 7. Direct Native 4K (`scale=200%`, `60 fps`) Unified Modal Cloud Pipeline
- **Default Master = Direct Native 4K Cycles Render (`2160×3840 @ 60 fps`, `1800` frames / `30.0s`)**:
  - Build in `episodes/<episode-name>/` and ship via `.github/workflows/render-episode-4k.yml` (`workers=10, samples=16, upscale_4k=true`) → Release `<episode-name>-4k` (`<safe_name>_4k.mp4`).
  - **Native 4K Lock**: In `render_on_modal.py`, when `upscale_4k=True` and `not draft_preview`, force **`scale = 200`** (renders native `2160×3840` directly in `Blender 5.3.0` Cycles `OPTIX` + GPU `OIDN` across `10` GPUs: `gpu=["L4", "A10G", "T4"]`, worker `cpu=4.0, memory=8192, timeout=5400`, coordinator `cpu=8.0, memory=16384, timeout=7200`).
- **`--qa-frames` & `--draft-preview`**: Support `--preview-frames <csv>` in `build_*_scene.py` and `--qa-frames "1,45,..."` in `render_on_modal.py` (`scale=67` `724×1286, samples=16`), plus `--draft-preview` (`scale=67, 30 fps, 900` frames `range(1,1801,2), samples=8–10` → `<safe_name>_draft_720p.mp4` `~$0.25–$0.35`).
- **Auto Drift Guard, ARRI-Alexa Graph & Warm Cache**: Auto-run `generate_audio.py --rebuild-all` in `render_on_modal.py` if `timeline.json` (`narration_lines`/`audioVersion`) drifts from `voice_manifest.json`. Encode with `scale=2160:3840:flags=lanczos` (no `:accurate_rnd=1`), `unsharp=5:5:0.45:5:5:0.0`, bloom `eq=brightness=-0.52:contrast=2.8,gblur=sigma=22` + `screen:all_opacity=0.20` (1080p: `sigma=12, opacity=0.22`), `libx264, High@L5.2, CRF 15, yuv420p, AAC 320k @ 48 kHz, +faststart`. Keep `studio_image` byte-identical to `/opt/newton_repo` warm cache (`git fetch --depth 1 -q origin main && git reset --hard -q origin/main`).

---

## 8. Strict `1 Agent = 1 Single Focused Task` Crew Rule
- **NEVER combine 2–3 roles in one subagent.** Split across 11 non-overlapping targets bound by `<slug>_contract.py`: (1) `<slug>_contract.py + PRODUCTION_CONTRACT.md`, (2) `<slug>_materials.py`, (3) `<slug>_env.py`, (4) `hero_*_asset.py`, (5) `characters.py`, (6) `cinema_camera.py + verify_framing.py`, (7) `gen_voice.py`, (8) `gen_subtitles.py`, (9) `gen_sfx.py`, (10) `gen_bgm.py`, (11) `generate_audio.py + build_*_scene.py + render_on_modal.py`.

---

## 9. Mandatory Modal 720p+ HD Visual QA (`--qa-frames`), Mute Test & V16 Gate
Pass ALL 5 gates before `--draft-preview` or Native 4K:
1. `python -m compileall -q src audio` + AST undefined-name check on all `.py` files.
2. `python src/verify_framing.py` (**100% PASSED** — NDC zones, crown `<= 0.88`, 8-corner bounds, ray-cast doorway clearance, subtitle clearance).
3. Live `0.2s` 4K `ffmpeg -filter_complex` dry-run with `subtitles/subtitles.ass`, `subtitles/fonts/`, `AAC 320k @ 48 kHz`.
4. Audio & sync audit: `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, `±1f` `EV` Foley sync, `250–400ms` climax BGM mute, room tone, zero truncation, manifest match.
5. **Modal `720p+` HD Cycles Inspection (`--qa-frames`, `>= 724×1286, samples >= 16`, OPTIX + OIDN)**: Render all 6 beats + **Beat-1's 3-shot hook (`1A, 1B, 1C`)** + climax frames, and inspect **EVERY frame with `view_file`**:
   - **Frame-1 Mute Test**: `f=1` sells silhouette, stakes, and curiosity in `<0.5s` muted.
   - **AgX Human Realism**: Warm-graded 4K skin (zero chalky pallor), catchlit eyes + tear meniscus, forward `-Y` facing, zero A-pose, clean helmet/collar/mic clearance, full crown headroom.
   - **Tactile & Ray-Clear Cinema**: VDI-30 plastic, micro-weave textiles, wet Coat `0.65–0.85`, champagne/anisotropic metals, 3D fiber splines, real destruction, unobstructed open doorways, Mode A/B/C/D lighting (`p05 >= 0.28` clinical), zero sclera CA, zero unwanted plaques, sentence-case subs at `NDC Y = -0.560..-0.568`.

---

## 10. Viral Shorts Roadmap Memory (`VIRAL_SHORTS_ROADMAP.md`)
- Pick the first `⬜ TODO` row in [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md) on `"next video"`, mark `🟡 IN PROGRESS` at start and `✅ 4K (<tag>)` on delivery in the same commit.

---

## 11. Pre-Push & Native 4K Shipping Checklist
- Remove `voice_stem.wav`, `bgm_stem.wav`, `sfx_stem.wav`, and `__pycache__` (keep `master_audio.wav`, `voice_manifest.json`, required `audio/samples/*.wav`); write episode `README.md` (6-beat table + Native 4K `2160×3840` 60fps / 320k specs); verify `AGENTS.md < 23.5 KB`.
- Run `.github/workflows/render-episode-4k.yml` (`workers=10, samples=16, upscale_4k=true`), verify `ffprobe` (`2160x3840, 60/1, 1800` frames, `30.0s`) and Release `<safe_name>_4k.mp4`, then mark roadmap `✅ 4K`.
