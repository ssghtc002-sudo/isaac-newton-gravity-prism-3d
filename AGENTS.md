# AGENTS.md — 3D Science & Action Short Playbook (V17 `@zackdfilms` Real-Asset & Native-4K Standard)

Creative & engineering rules from **10 `@zackdfilms` viral Shorts (`~68M` views)** across Medical, Macro, Biology, Vehicles, Fire, Ballistics & Gadgets — hardened across **Ep #1–#17**. **MANDATORY SKILL**: Invoke `lookup_skill("blender-cinema-animation")` (+ `src/studio_animation.py`, `src/studio_camera_presets.py`, `src/studio_mocap_lipsync.py`) before writing any motion, camera, rig, physics, or scene code. *(Keep `AGENTS.md < 23.5 KB`.)*

---

## 0. Research-First, Multi-Catalog Asset Discovery, 3-Shot Hook & 9:16 Camera Grammar
- **Deep Research & 9-Catalog Discovery First (ZERO Code/Script/3D Before Research)**:
  1. **Verified Science & History**: Confirm exact physics, dimensions, failure chains, and dates — zero myths.
  2. **Multi-Source Search (`src/cc0_assets.py`)**: Query real `.blend`/`.glb`/`.mhclo`/`.stl`/`.exr`/`.fbx` first (`blendkit|polyhaven|ambientcg|hra|nasa|printables|icosa|hdrmaps|sketchfab`). **ZERO-BOXY-`bmesh` LAW**: NEVER hand-code `bmesh` cubes/cones/spheres for humans, clothes, gear, weapons, vehicles, furniture, organs, teeth, or spacecraft when real sculpted/scanned assets exist!
  3. **Surprising Insight**: Distill the #1 counter-intuitive fact driving the `0–3s` hook, `12s` re-hook, and Money-Shot.
- **Zero-Clone DNA (`PRODUCTION_CONTRACT.md`)**: Never reuse camera paths, palettes, sets, or hooks. Lock: (1) **Lighting Mode (A–D) + `.exr` HDRI**, (2) **Hero Money-Shot**, (3) **narrative angle**, (4) **sonic palette**.
- **Zack D. Films Direct Script Law (`~2.8–3.2 wps`, duration fits script)**:
  - **Direct Opener (`0–3s`)**: Start straight in the mechanism on Word 1 (`"When a nuclear bomb detonates, explosives fire inward..."`). **ZERO** meta-intros/fluff (`"How does X work?"`, `"Let's slice it open"`, `"Ever wonder..."`).
  - **Simple Step-by-Step**: Plain words, 8–14 word beats, zero gimmicks; mid-video stage pivot (`"But in a modern..."`) → clean payoff/loop.
- **3-Shot Beat-1 Hook (`f=1..300`, `0–5s`) & Cadence (`cinema_camera.py`)**:
  - **Beat-1 Hook**: **`1A (0.0–1.3s)`** macro Mute Test (`65–105mm, f/1.8–2.2`) → **`1B (1.3–3.2s)`** front-3/4 human strain (crown `NDC Y <= 0.88`, hands `NDC Y >= -0.50`) → **`1C (3.2–5.0s)`** climax or cutaway dive.
  - **Single-Scene Continuous Storytelling Law (ZERO Disconnected Void Cuts)**: Explain the entire mechanism **inside the SAME continuous 3D scene & world** via real motion → slow-mo freeze → in-place translucent X-Ray / cutaway dive straight inside the actual object → pull back out to payoff. **NEVER teleport** mid-video to a separate floating black-void stage or disconnected bench!
  - **3-Speed Cadence (`~1.4–2.0s` ASL)**: **`1.0–1.5s` setup** → **`3.5–5.0s` sustained climax** → **`1.5–2.0s` payoff**; bridge macro dives via smooth X-Ray push-ins & match-cuts.
- **9:16 Framing, Motion Blur & Chromatic Discipline**:
  - **1st-Person 3-Tier (`18–22mm`)**: Gauges/horizon + hands/controls + pedals/feet + `20°–45°` Dutch rolls.
  - **3-Plane Macro (`85–120mm, f/1.4–f/2.4`)**: Blurred foreground (`5–12cm`) → hero at `NDC Y ≈ 0.0` (`-0.24..+0.60`) → backdrop (`35°–50°` diagonals).
  - **Specialty Angles**: `55%`-Occluded OTS (`65–85mm, f/2.0`), Worm's-Eye (`20–24mm, Z≈0.14m, f/6.3–8.0`), Low Bumper (`100–135mm, f/2.8–4.0`), Rising Crane (`35°→55°`), Curved-Earth (`24–28mm` + `1.018×` Fresnel).
  - **Motion Blur & CA**: `use_motion_blur = True` (`shutter = 0.35–0.50`; **`0.55–0.65`** projectiles/limbs/wheels); `0.08x` slow-mo; spring shake; **180° Axis**. `Lens Distortion <= 0.002` (`0.0` preferred) on faces/eyes/clinical shots; `0.004–0.008` + `Glare(FOG_GLOW)` only on wide action.
- **4 Lighting Modes + Mandatory 32-Bit `.exr` HDRI IBL (`*_env.py` + `cc0_assets.apply_hdri_world`)**:
  - **Real `.exr` Reflections**: Light metals, eyes, glass, and wet organs with Poly Haven or HDRMaps (`fetch_hdrmaps_exr` 4K–10K) 32-bit `.exr` (`studio_small_09`, `hospital_room_2`, `kloppenheim_06_puresky`) via `apply_hdri_world(..., camera_bg_linear=...)`!
  - **Mode A — Teal Cyclorama**: Matte teal (`#227e92`, linear `(0.016, 0.210, 0.286)`) or radial cyan (`#479fb5 → #a7ccc4`) vs warm hero; gate `#37edfd` skies via `LightPath.Is Camera Ray`.
  - **Mode B — Clinical OR**: **`p50 = 0.62–0.72, p05 >= 0.28`**, `hospital_room_2` `.exr` + `1.5–2.0m` `6000K` softbox + powder-blue (`linear (0.24, 0.50, 0.78)`) + `8000K` fill + cavity AO.
  - **Mode C — Architectural / Outdoor**: `.exr` sky (`6000–8000K`) + `0.6°–1.2°` sun shadows vs `2600–3400K` practicals, **`5600K` LED troffers** (`Strength 8–14`) in `#15161a` ceilings, **`2.5–3.5×` bright doorways**, real exterior behind glass.
  - **Mode D — Nocturnal / Satin Macro / Space**: `2000–2200K` micro-practical (`Radius 0.015–0.025m`) vs `sRGB 6,9,20` shadows; warm-mauve **satin stage** (`Metallic 0.40–0.55, Roughness 0.25–0.34`); or **`#020202` space (`p05 < 2`)** + `1.018×` Fresnel. Tight contact/AO shadows + **`+8–12%` warmer/brighter** target tile.

---

## 1. V17 9-Source Real 3D Asset Hierarchy, 4K PBR, BSDF Library & Real Physics (`src/cc0_assets.py`, `src/studio_physics.py`)
- **Direct Real-Asset Hierarchy (`src/cc0_assets.py` — Zero-Key Headless Cached on `/mnt/studio_cache/cc0`)**:
  1. **Props, Vehicles, Weapons, Animals & Rigged Soldiers (`.blend` / `.gltf` / `.stl`)**:
     - **Blendkit Free API (`load_blendkit_model` / `load_blendkit_material`)**: 25k+ free Cycles `.blend` models, props, vehicles & 699 rigged characters (`is_free:true`; auto-strips stray `CAMERA`/`LIGHT` while keeping Armature skinning) + **Blender Studio Rigs** (`Einar v1`, `Rain v3`, `Snow v2`).
     - **Poly Haven (`load_polyhaven_model`)** + **Printables GraphQL (`load_printables_model` — 2M+ CAD `.stl` gears, locks, turbines, syringes)** + **Icosa (`load_icosa_model`)** + **Blender 5.3 CC0 Libraries** (`charge`, `rileyb3d`, `alex_chamberlain`) + optional `SKETCHFAB_API_TOKEN` (`fetch_sketchfab_glb`).
  2. **Medical, Anatomy, Molecular, Space & Museum Scans**:
     - **NIH HuBMAP HRA (`load_hra_organ`)**: 71 clean `.glb` organs (`heart`, `lung`, `brain`, `kidney`, `liver`, `eye`).
     - **Z-Anatomy (`load_zanatomy_part`)**: 3,600+ labeled human bones, teeth, jaw, eardrum, muscles, nerves & vessels appended selectively from `.blend` + **`molecularnodes`** (`extensions.blender.org`) for PDB/AlphaFold DNA/proteins.
     - **NASA 3D (`load_nasa_model` — 257 `.glb`/`.blend` spacecraft/suits)** + **Smithsonian 3D (`load_smithsonian_model` — 3,500+ CC0 photogrammetry `.glb`s)**.
  3. **AI 3D Fallback (`ai_3d_textured_gen_modal.py`) & `bmesh` Scope**: Generate custom `.glb`s on Modal (`Hunyuan3D-2 Paint` → `resolve_ai_model`) ONLY when no real library asset exists. Reserve `bmesh` strictly for boolean cutters, fasteners, knurling, micro-bevels (`0.0005–0.003m, segs=2–3`), and **`50–250+` 3D splines (`0.4–1.0mm`)** (zero alpha cards).
  4. **Blocked Domains**: NEVER fetch from `ihdri.com` (hijacked), `freepbr.com` (non-commercial), `rigmodels.com` (rips), `readyplayer.me` (dead), or `sharetextures.com`.
- **Real 2K/4K Box-Projected PBR (`cc0_assets.build_pbr_material`) + `@zackdfilms` BSDF Library**:
  - Load 2K/4K Albedo/Roughness/NormalGL/AO/Metallic/Opacity maps (`fetch_polyhaven_pbr`, `fetch_ambientcg_pbr` incl. `Decal`, `load_blendkit_material`, `box_projection=True, box_blend=0.25`) + specialized shaders:
  - **VDI-30 Pebbled Plastic**: `IOR 1.49, Rough 0.30–0.52, Coat 0.08`, Object `Noise(450–750, Detail 9)` + `Voronoi Smooth F1(1100)` → `Bump(Dist 0.0005m, Str 0.06–0.45)`.
  - **Textiles & Leather**: 1000D weave (`1.8mm, Rough 0.78, Sheen 0.40`); denim (`Scale 550, Rough 0.72–0.92, Sheen 0.35`); ribbed knit (`Wave, Rough 0.86–0.95, Sheen 0.45–0.55`); leather (`Voronoi F1 350–500, Rough 0.44–0.68`); worn vinyl (`Pointiness + Noise`).
  - **Metals, Clearcoat & Mercury**: Champagne gold `(0.95, 0.76, 0.42), Metallic 1.0, Rough 0.10–0.24`; Anisotropic/blued steel `Metallic 0.88–0.98, Rough 0.09–0.36, Anisotropic 0.45–0.65` (`Coat 0.20`); Automotive `Metallic 0.55–0.70, Rough 0.22–0.28, Coat 1.0, Coat Rough 0.03–0.06, IOR 1.55`; lacquer (`Rough 0.05–0.16, Coat 0.90–1.0`); Mercury `(0.92, 0.94, 0.96), Metallic 1.0, Rough 0.015–0.035` oblate beads (`Z-scale 0.65`) on dark wood (`albedo < 0.15`).
  - **Clinical Tissue, Bone, Wet Coat, Bio-Gel & Asphalt**: Fascia `(0.44, 0.14, 0.18), SSS 0.20, Rough 0.38–0.50, Coat 0.18` + 3D vessels (**ZERO glossy blood pools**); Bone `(0.56, 0.54, 0.49), Rough 0.50–0.62, SSS 0.10–0.15, Bump 0.04`; Wet organs/chitin/food `SSS 0.20–0.75, Coat 0.65–0.85, Coat Rough 0.06–0.12, Coat IOR 1.38–1.56` vs dry crust/bone (`0.78–0.90`); Bio-Gel `Normal.Z > 0.85` frosted top (`0.22–0.28`) vs glassy walls (`0.04–0.07, IOR 1.36`, shadow bypass) + `Principled Volume` + filaments; Asphalt `0.48` lanes vs `0.72` shoulders.
- **Baked Real Physics (`src/studio_physics.py`)**: Bake Bullet `RigidBody` (`kinematic_until_frame`), `Cloth` (`pressure_force` + `add_wind_force`), and `shatter_mesh_voronoi` (`bake_all_simulations`, never fake `sin/cos` shatter): (1) **Progressive Hero Deformation**, (2) **Petaled Sheet-Metal Puncture**, (3) **Drywall Dust Burst**, (4) **Voronoi Masonry Shatter (`25–40` beveled shards)**.

---

## 2. Photoreal Eyes, AgX Warm Skin, Real MakeHuman Wardrobe & Mocap (`src/mpfb_characters.py`)
- **Photoreal Eyes & Tear Meniscus**:
  - `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False` (`caustics_refractive = False`); `node.node_tree = node.node_tree.copy()` per actor.
  - Warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24, InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission via `InnerOuterLayerColorSwitch` (pupil `0.0`; shadow-side dimmer).
  - Outer cornea: Camera-ray front-facing `LayerWeight(Fresnel, 0.34)` mixing `Transparent` + `Glossy(Roughness=0.014)` (`Backfacing`/non-camera → `Transparent`).
  - **`0.8mm` lower-lid tear meniscus** (`IOR 1.333, Rough 0.02`) on ECUs + `0.42m` `AREA` catchlight (`52 W` day / `62 W` night, `diffuse_factor = 0.11–0.28, specular_factor = 1.75–1.80`).
- **Mandatory AgX Warm Skin Grading & Micro-Hair**:
  - Walk copied `Principled BSDF` groups (`warm_grade_mpfb_skin`) and insert **`ShaderNodeGamma(1.16) → ShaderNodeHueSaturation(Hue=0.495, Sat=1.16, Val=0.84)`** on `Base Color` (`Roughness = 0.44, Specular IOR Level = 0.42`), preserving 4K pores/lips/brows.
  - Skin `SSS Weight 0.22–0.35` (`Random Walk (Skin), Radius (1.0, 0.35, 0.20)`), boosted to **`0.50–0.85`** on backlit ears/fingertips (`Radius (1.0, 0.22, 0.12)`). Add **3D eyebrow cards**, `1–2mm` scalp/jaw stubble or real `.mhclo` beards (`bodyparts05`/`06`), pores, and forehead/glabella wrinkles.
- **MPFB2 Rest-Facing (`-Y`), Zero A-Pose, Real Sculpted Wardrobe & Mocap**:
  - **Rest-Facing**: MPFB2 spawns facing **`-Y`** (`yaw=0° → -Y`, `yaw=180° → +Y`, `yaw=-90° → -X`) — verify forward normal vs controls/doors so crew NEVER face backward.
  - **Zero A-Pose & Clean Shrink**: Keyframe clavicle-coupled arms (`apply_arm_with_clavicle`) + lowercase hand keys (`apply_hand_gesture(..., hand.lower())`) or retarget **CMU `.fbx` mocap (`fetch_cmu_mocap_fbx`)**; include `upperarm`/`lowerarm` (stop before `wrist`/`hand`/`neck`) in `UnderClothes_Shrink (-0.011)` before `ARMATURE`; set `use_connect = False` in `EDIT` mode (`edit_bones`).
  - **100% Real Sculpted Garments (`ensure_makehuman_packs` + `.glb`)**: Equip real `.mhclo` garments (`equipment03` `mindfront_tactical_vest_male`, `hats02`/`hats04` helmets, `shirts02` `elvs_male_shirt_untucked_bd1` / `mindfront_lusekofta`, `suits03` cargo pants/uniforms, `gloves01` `toigo_gloves_short`, `shoes03` boots — never `elvs_male_boho_top1`, **NEVER `bmesh` vests/collars/pockets!**); keep `boom mic Z < eye Z`, crown/helmet `NDC Y <= 0.88`.
  - **Somatic Acting & Witness**: Breathing, asymmetric blinks (`3f/5f` every `2.5–4s`), **eye saccades leading head turns by `4–6f`**, kinetic-chain recoil (`hand → shoulder → torso → head`), `-5.0°` `orbicularis03`, `jaw <= 14.0°` (speech `8.5°–9.5°`, shock `10.5°–13.5°`) with `jaw_calm` smile attenuation + reacting witness on emergencies (`f/1.8–2.2`).

---

## 3. Diegetic Visual Storytelling & Pixel-Locked `@zackdfilms` Subtitles
- **Default = ZERO Floating 3D Text Plaques**:
  - Show physics via **6 Diegetic Languages**: (1) **Mesh Highlight Pulses** (`0.8–1.5s, Emission 0.8–1.8`), (2) **Removed-Cover & Laminated Cutaways** (`Solidify + Bevel`, `4–8mm` walls) or soft peepholes, (3) **Wave Contours (`TexWave`) & Vascular/Nerve Splines** (`Emission 4.5–6.0` in backlit SSS), (4) **Diegetic Hazard Lamps** (crimson/cyan inside mechanisms), (5) **Minimal Quantifiers ONLY When Needed** (`1.5–2mm` pastel arrows `Emission 1.8–2.5`, bare calipers `|← 0.03 mm →|`, tabular odometers, single crimson angle), (6) **3D Scale/Time Props** (3 stacked Cybertrucks = `20,000 lbs`, salt crystal, 3D calendar, CCTV monitor).
  - **Obsidian Plaque Fallback (ONLY When Requested on `f/7.5+` Blueprint Cuts)**: Beats 1, 4, Climax, and Beat 6 stay **100% plaque-free**. Spec: chamfered obsidian (`Base (0.008, 0.012, 0.020), Rough 0.45, visible_shadow = False`), `|N.z| > 0.85` metallic text (`Emission 1.35–2.10`), `char_h_ndc >= 0.032–0.042`, `DejaVuSans-Bold.ttf` (`·₁₂²−×→εΦρ`), `focus_dist ± 0.15m` at `fstop >= 7.5, NDC Y >= -0.45`.
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920` lock **`Y = 1470–1540 px`** (`center ≈ 1502–1505 px` = **`NDC Y = -0.560..-0.568`**), cap **`56–70 px` (`2.9%–3.65% H`)**; **Natural Sentence Case / Lowercase** (NEVER ALL-CAPS), `DejaVuSans-Bold.ttf`, **`1–4` word single-line chunks**, `#FFFFFF` fill + `3–4 px` `#000000` outline + tight shadow, **ZERO box / multi-color clutter**; drop **`1.0s` early** on silent finales.

---

## 4. Cutaways, 16-Bit AgX Compositor, Volumetric VFX & Blender 5.3 Traps (`src/studio_compositor.py`)
- **100% Local-Space Shaders**: Bind `ScanZ`, `BurnZ`, `TexWave`, peepholes, bump, and plasma to `TexCoord.Object` on the prop's local root Empty (NEVER World `Geometry.Position`).
- **Cutaway Hierarchy**: (1) **Live `EXACT` Boolean (`studio_physics.add_live_boolean_cutaway`) / Solid Laminated (`Solidify + Bevel`)** / cover removal, (2) **Soft Peephole** (Empty distance → `MapRange(Smoothstep)` → `MixShader(Transparent, Principled)`), (3) **Hollow Fresnel X-Ray (Skeleton/Fuselage Only)**: clothes/hair/eyes/teeth 100% transparent; shell = `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.8))`; enclosed glass `<= 0.24` (`front_glass <= 0.14`); X-ray = `0.0` on Beat 6.
- **16-Bit PNG + `AgX` Optical Compositor (`src/studio_compositor.py`)**: **`16-bit PNG` (`color_depth='16'`)**, 6-blade bokeh (`configure_cinema_dof`), linear-light `Fog Glow` + Lift/Gain in Blender 5.3 (`setup_agx_compositor`, `scene.compositing_node_group` + `NodeGroupOutput` + **`compositor_device = 'CPU'`** — NEVER removed 4.x `scene.node_tree` / `glare_type`).
- **Trails, Fire, Vapor & Shadow Bypass**: Morph hollow cyan vortex tori (`<0.6m`, `0.25–0.45m` bokeh) into ribbed slipstream streaks (`>1.5m`); **3-Layer Fire** = 3D displaced blackbody flames + backlit `Principled Volume` smoke + `0.5`-shutter ember streaks; **Toxic/Steam Vapor** = desaturated sage (`Sat <= 22%`, `#89aa89`, never neon green); open cones (`end_fill_type="NOTHING"`). Route **`LightPath.Is Shadow Ray -> Transparent BSDF`** on glass (`Transmission > 0.5`), grates, bio-gel walls, and X-ray shells.
- **Blender 5.3 Traps**: Index `ShaderNodeMix` from `node.inputs[2:]` (`[2],[3]` FLOAT; `[6],[7]` RGBA — NEVER filter by `.type == "VALUE"`); append `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`); use `iter_action_fcurves()` for Slotted Actions; `cycles.transparent_max_bounces >= 16`.

---

## 5. Pure-Python `*_contract.py` SSOT, Handoffs & Ray-Verified Framing QA
- **Pure-Python SSOT (`src/<slug>_contract.py` + `PRODUCTION_CONTRACT.md`)**: Centralize `FPS = 60, TOTAL_FRAMES = 1800, AUDIO_VERSION, BEATS, EV` (synced `±1f` to audio), world coords, and deterministic kinematics (`handle_grip_world_at(f)`, `door_swing_deg_at(f)`, `actor_eyes_world_at(f)`) in a zero-`bpy` module shared across 3D, audio, and QA.
- **World-Space Handoffs**: Unparent transferring props/debris into World Space on exact trajectories (`0.000mm` error) + `CONSTANT` hide when exited; sample IK/FK at `step=5` + `1–3f` impact windows (`~450–550` keys, build `< 75s`).
- **8-Corner & Ray-Cast QA (`src/verify_framing.py` — `< 0.2s`, 100% PASSED)**: Verify across every beat/sub-shot: (1) hero/eyes in `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown/helmet `NDC Y <= 0.88`; (2) **8 bounding corners** inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= 0.72`; (3) **3D camera-to-hero ray-plane clearance** (`_ray_y_at_x`) through doorways/windows/cutouts.

---

## 6. Modular 5-File Audio, Hybrid CC0 + 3-Layer Foley & Dynamic BGM (`audio/`)
- **5-File Split**: `gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py` via `generate_audio.py --rebuild-all` → `audio/output/master_audio.wav` + `voice_manifest.json` + `subtitles/subtitles.ass`.
- **Voiceover (`edge-tts` — `gen_voice.py`)**: `en-US-BrianNeural`; NEVER hard-slice (`[:max_samples]`) — comma phrasing + `atempo <= 1.12x` + **`120–220ms` pre-twist silence** (`+4%` escalation, `-5%` reveal) + EQ (`+2 dB @ 120 Hz`, `+2.5 dB @ 3.2 kHz`, de-ess).
- **Hybrid CC0/PD + 3-Layer Foley (`gen_sfx.py`)**: Real **CC0/PD WAVs** (`audio/samples/`) + procedural **Sub (`40–80 Hz`)**, **Mid (`200 Hz–2 kHz`)**, **High (`4–12 kHz`)** synced **`±1f` (`16 ms`)** to `EV`, whip-pan whooshes, stereo debris, and **Room Tone Bed**.
- **3-Act BGM & Climax Mute (`gen_bgm.py`)**: Beat 1–2 pulse → Beat 3–5 tension → **`250–400 ms` BGM mute (`EV["bgm_silence_start"]..EV["bgm_resume"]`)** at peak impact → Beat 6 swell. Master `48 kHz` stereo, vocal-pocket EQ (`250–3500 Hz`), `-9.5 dB` sidechain ducking, **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBFS`**, **`AAC 320k @ 48 kHz`**.

---

## 7. Direct Native 4K (`scale=200%`, `60 fps`), Fast-QA & Turbo Modal Pipeline (`src/studio_modal.py`)
- **Default Master = Direct Native 4K (`2160×3840 @ 60 fps`) via `.github/workflows/render-episode-4k.yml` (`workers=10, upscale_4k=true`)**:
  - **Turbo GPU & NVMe Tarball Pipeline**: RT-core `gpu=["RTX-PRO-6000", "L40S"]` for 4K & `["L40S", "L4"]` for QA/Draft (**`scaledown_window=15`** on batch workers; NEVER non-RT `A100/H100/B200`), `workers=10`, runtime `CYCLES_BACKEND=OPTIX` + `OIDN_GPU=1`, **interleaved striping (`frames[i::workers]`)**, `compression=1`, local NVMe `/tmp` render + **1 `.tar`/worker** unpacked in parallel (`ThreadPoolExecutor`) — ZERO FUSE I/O! Native 4K (`scale>=200`): post-AgX 32-bit float `8-bit PNG` + `adaptive_threshold=0.03` (`12 spp`, `5×` smaller). Keep `studio_image` warm-cached!
- **V18 Sub-30s Fast-QA Memory (ALL Future Episodes)**:
  - **Clean Stripped Asset Cache**: Strip unused Blendkit weapons/scenes once into `/mnt/studio_cache/clean_blends/<id>.blend` (`452 MB → ~25 MB`, `55s → 2s` load).
  - **Persistent Warm QA + Beat-Skip + 3-Tier Ladder**: Use deployed `modal deploy` warm GPU (`scaledown_window=600`), skip hidden-beat assets on `--preview-frames`, and run **Tier 1 Turbo (`540×960, 4–8 spp/EEVEE`, 1 warm GPU for `<=6` frames)** for pose/face/label checks → **Tier 2 Fast HD (`724×1286, 10–12 spp`)** → **Tier 3 Full HD (`1080×1920, 16 spp`)** + `--qa-strip` / `--draft-preview`.
- **Finishing**: Auto-run `generate_audio.py --rebuild-all` on drift. Encode `scale=2160:3840:flags=lanczos`, `unsharp=5:5:0.45:5:5:0.0`, `libx264 -preset fast, High@L5.2, CRF 15, yuv420p, AAC 320k @ 48 kHz, +faststart`.
- **TURNA Fallback**: `TURNA_API_KEY` env var (or `/tmp/turna_key.json`) + `/tmp/turna_12f.py` (`4× RTX 4090`; ignores `.blend` `frame_step`; free trial = `250` images cap, ~238 left — use for QA only & alert near 250).

---

## 8. Strict `1 Agent = 1 Focused Task` & Hard `<= 350 Lines/File` Modularity Law
- **HARD `<= 350` LINES/FILE CAP (ZERO EXCEPTIONS)**: **NO episode file (`src/*.py`, `audio/*.py`, `render_on_modal.py`, `*.md`) may exceed `350` lines!** Split subsystems into clean `<350`-line focused submodules (e.g., `mat_surfaces.py` + `mat_optics.py`; `hero_gpu.py` + `hero_euv.py` + `hero_cuda.py`) behind thin facades.
- **NEVER combine 2–3 roles in one subagent.** Split across non-overlapping `<350`-line targets bound by `<slug>_contract.py`: (1) `*_contract.py + PRODUCTION_CONTRACT.md`, (2) `*_materials.py`, (3) `*_env.py`, (4) `hero_*.py`, (5) `characters.py`, (6) `cinema_camera.py + verify_framing.py`, (7) `gen_voice.py`, (8) `gen_subtitles.py`, (9) `gen_sfx.py`, (10) `gen_bgm.py`, (11) `generate_audio.py + build_*_scene.py + render_on_modal.py`.

---

## 9. Mandatory Modal 720p+ HD Visual QA, `60-Frame` Contact-Sheet (`src/qa_strip.py`) & V17 Gate
Pass ALL 5 gates before `--draft-preview` or Native 4K:
1. `python -m compileall -q src audio`, `audit_animation_scene.py` (5.3 traps, AST, `wc -l <= 350`).
2. `verify_framing.py` (**100% PASSED**) + `contract_playblast.py` (continuity/loop/NDC/ray-cast `< 3s`).
3. Live `0.2s` 4K `ffmpeg -filter_complex` dry-run with `subtitles/subtitles.ass`, `subtitles/fonts/`, `AAC 320k @ 48 kHz`.
4. Audio & sync audit: `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, `±1f` `EV` Foley sync, `250–400ms` climax BGM mute, room tone, zero truncation, manifest match.
5. **Modal `720p+` HD Cycles Inspection (`--qa-frames` + `src/qa_strip.py` 60-Frame `0.5s` Contact Sheets & Telemetry, `>= 724×1286, samples >= 16`, OPTIX + OIDN)**: Render hero beats + 60-frame `0.5s` strip, verify `qa_telemetry.json` (`passed=True`, clinical `p05 >= 0.28`, zero dark/blown frames), and inspect **EVERY frame & sheet with `view_file`**:
   - **Frame-1 Mute Test**: `f=1` sells silhouette, stakes, and curiosity in `<0.5s` muted.
   - **AgX Human & Wardrobe Realism**: Warm-graded 4K skin, catchlit eyes + tear meniscus, `-Y` facing, zero A-pose, **100% real sculpted garments/gear (ZERO boxy `bmesh` vests/collars/pockets)**, clean helmet/mic clearance, full headroom.
   - **Real-Asset & Ray-Clear Cinema**: Real Blendkit/PolyHaven/HRA/Z-Anatomy/NASA/Printables `.blend`/`.glb`/`.stl` models, 2K/4K box-projected PBR + `.exr` HDRI reflections, baked `studio_physics` shatter/cloth/boolean cutaways, 16-bit AgX `Fog Glow` + 6-blade bokeh, unobstructed doorways, zero sclera CA, zero plaques, sentence-case subs at `NDC Y = -0.560..-0.568`.

---

## 10. Channel Identity (`Goyal S Mo`) & Roadmap Memory (`VIRAL_SHORTS_ROADMAP.md`)
- **Official Channel Branding (`Goyal S Mo` — 100% In-World 3D Only, ZERO 2D Overlay)**: Just like `@zackdfilms`, NEVER put a floating 2D ASS text watermark overlay on the video! Integrate **`Goyal S Mo`** authentically **inside the 3D scene** via 1–2 diegetic physical placements (e.g., lab wall stencil `"GOYAL S MO LAB"`, vehicle/prop badge, telemetry bezel engraving, or test-bay decal).
- **Roadmap**: Pick the first `⬜ TODO` row in [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md) on `"next video"`, mark `🟡 IN PROGRESS` at start and `✅ 4K (<tag>)` on delivery.

---

## 11. Pre-Push & Native 4K Shipping Checklist
- Clean `*_stem.wav` & `__pycache__` (keep `master_audio.wav`, `voice_manifest.json`, required `audio/samples/*.wav`); write episode `README.md`; keep `AGENTS.md < 23.5 KB`.
- Render Native 4K (`2160x3840, 60fps, 1800f, 30.0s`) via Modal (`render-episode-4k.yml`) or Colab (`colab_render_runner.py`), verify `ffprobe` + Release, mark roadmap `✅ 4K`.
