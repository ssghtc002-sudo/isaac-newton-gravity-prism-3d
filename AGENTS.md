# AGENTS.md — 3D Science & Action Short Playbook (V19 Cinema Day-1 & Native-4K Standard)

Studio engineering & look-dev playbook for **`Goyal S Mo`** viral 9:16 3D Shorts (`Blender 5.3.0` Cycles + `AgX - Punchy`, Direct Native 4K `2160×3840 @ 60 fps`). **MANDATORY**: Before writing any motion, camera, rig, physics, or scene code, read [`skills/blender-cinema-animation/SKILL.md`](skills/blender-cinema-animation/SKILL.md) (shared toolkit: `src/studio_animation.py`, `src/studio_camera_presets.py`, `src/studio_mocap_lipsync.py`, `src/studio_rig_ik.py`, `src/studio_vfx.py`, `src/studio_framing_qa.py`, `src/studio_audio_dsp.py`). **ZERO BASIC FIRST DRAFTS**: Every new episode MUST launch at V5.2 cinema graphics + orchestral/real-Foley audio quality on Pass 1. *(Keep `AGENTS.md < 23.5 KB`.)*

---

## 0. Research-First, Zero-Clone DNA, Direct Script & 9:16 Camera Grammar
- **Research & Multi-Catalog Asset Discovery First (ZERO Code/3D Before Research)**:
  1. **Verified Science & History**: Confirm exact physics, dimensions, failure chains, and dates — zero myths.
  2. **Real Assets First (`src/cc0_assets.py`)**: Query real `.blend`/`.glb`/`.mhclo`/`.stl`/`.exr`/`.fbx` first (`blendkit|polyhaven|ambientcg|hra|nasa|printables|icosa|hdrmaps|sketchfab`). **ZERO-BOXY-`bmesh` LAW**: NEVER build blocky `bmesh` primitives for humans, clothes, gear, weapons, vehicles, organs, or spacecraft when real sculpted/scanned assets exist.
  3. **Surprising Insight**: Distill the #1 counter-intuitive fact driving the `0–3s` hook, mid-video pivot, and Money-Shot.
- **Zero-Clone DNA (`PRODUCTION_CONTRACT.md`)**: Never reuse camera paths, palettes, sets, or hooks. Lock: (1) **Lighting Mode (A–D) + 4K `.exr` HDRI**, (2) **Hero Money-Shot**, (3) **narrative angle**, (4) **orchestral/sonic palette**.
- **Direct Script Law (`~2.8–3.2 wps`, duration fits script)**:
  - **Word-1 Mechanism Hook (`0–3s`)**: Start straight in the action (`"When a nuclear bomb detonates, explosives fire inward..."`). **ZERO** meta-intros/fluff (`"How does X work?"`, `"Let's slice it open"`, `"Ever wonder..."`).
  - **Step-by-Step Clarity**: Plain words, 8–14 word beats, mid-video pivot (`"But in a modern..."`), clean payoff/loop.
- **3-Shot Hook (`0–5s`), Continuous World & 9:16 Camera Craft (`cinema_camera.py`)**:
  - **Hook**: `1A (0.0–1.3s)` macro Mute Test (`65–105mm, f/1.8–2.2`) → `1B (1.3–3.2s)` front-3/4 tension/cutaway → `1C (3.2–5.0s)` dive or climax.
  - **Single-Scene Continuous World Law (ZERO Void Teleports)**: Explain the whole mechanism **inside the SAME 3D world** via motion → slow-mo freeze → in-place cutaway/X-ray dive inside the actual object → pull back out to payoff.
  - **3-Speed Cadence (`~1.4–2.0s` ASL)**: `1.0–1.5s` setup → `3.5–5.0s` sustained climax → `1.5–2.0s` payoff; 180° Axis, 6-blade bokeh (`configure_cinema_dof`), `use_motion_blur = True` (`shutter = 0.35–0.50`; `0.55–0.65` fast projectiles/limbs/debris), spring recoil shake. `Lens Distortion = 0.0` (`<= 0.002` faces/clinical; `0.004–0.008` wide action only).
  - **9:16 Angles**: 3-Plane Macro (`85–120mm, f/1.4–2.4`, hero `NDC Y = -0.24..+0.60`), 1st-Person 3-Tier (`18–22mm`), `55%`-Occluded OTS (`65–85mm`), Worm's-Eye (`20–24mm`), Rising Crane (`35°→55°`).
- **4 Lighting Modes + Mandatory 4K `.exr` HDRI IBL (`*_env.py` + `cc0_assets.apply_hdri_world`)**:
  - Always light metals, eyes, glass, and terrain with real 32-bit `.exr` HDRIs (Poly Haven / HDRMaps 4K: `kloofendal_48d_partly_cloudy_puresky`, `kloppenheim_06_puresky`, `studio_small_09`, `hospital_room_2`).
  - **Mode A — Teal Cyclorama**: Matte teal (`linear (0.016, 0.210, 0.286)`) vs warm hero; gate bright skies via `LightPath.Is Camera Ray`.
  - **Mode B — Clinical OR**: `p50 = 0.62–0.72, p05 >= 0.28`, `hospital_room_2.exr` + `6000K` softbox + powder-blue bounce + `8000K` fill + cavity AO.
  - **Mode C — Outdoor / Architectural**: Real 4K `.exr` sky + crisp `0.6°–1.2°` sun shadows vs `2600–3400K` practicals, real exterior behind glass, `128×128` sculpted terrain + true-scale 2K/4K PBR (`aerial_rocks_04`). **ZERO muddy grey `Principled Volume` cloud/haze blobs** (they smudge frames and double render time); roads/structures MUST conform strictly inside terrain bounds (zero hillside clipping).
  - **Mode D — Nocturnal / Space / Macro**: `2000–2200K` micro-practical vs deep cool shadows (`sRGB 6,9,20`) or `#020202` space (`p05 < 2`) + `1.018×` atmospheric Fresnel.

---

## 1. Real 3D Assets, Day-1 Cinema Surfaces, Machined Detail & Baked Physics (`src/cc0_assets.py`, `src/studio_physics.py`)
- **9-Source Asset Hierarchy (Zero-Key Headless Cached)**:
  1. **Props/Vehicles/Weapons/Rigs**: Blendkit Free API (`load_blendkit_model`/`material`, strips stray `CAMERA`/`LIGHT`), Blender Studio Rigs (`Einar`, `Rain`, `Snow`), Poly Haven (`load_polyhaven_model`), Printables CAD `.stl` (`load_printables_model`), Icosa, Blender 5.3 CC0 Libraries, optional Sketchfab.
  2. **Anatomy/Science/Space/Museum**: NIH HuBMAP HRA (`load_hra_organ`), Z-Anatomy (`load_zanatomy_part`), `molecularnodes`, NASA 3D (`load_nasa_model`), Smithsonian 3D (`load_smithsonian_model`).
  3. **AI 3D Fallback (`ai_3d_textured_gen_modal.py`) & `bmesh` Standard**: Use Modal Hunyuan3D-2 ONLY when no catalog asset exists. When building precision mechanical/scientific cutaways in `bmesh`, NEVER ship low-poly or basic shapes: use smooth **`>= 24×48`** rings/shells (zero faceted circles or polar seam notches), machined wall thickness (`Solidify + Bevel`, `0.5–3mm, segs=2–3`), titanium collars/ribs, hex bolts/rivets, PCBs, and `50–250+` 3D spline cables/vessels (zero alpha cards).
  4. **Blocked Domains**: NEVER fetch from `ihdri.com`, `freepbr.com`, `rigmodels.com`, `readyplayer.me`, or `sharetextures.com`.
- **Day-1 Cinema PBR & Weathering (`cc0_assets.build_pbr_material`)**:
  - Load real 2K/4K Albedo/Roughness/NormalGL/AO/Metallic maps (`fetch_polyhaven_pbr`, `fetch_ambientcg_pbr`, `box_projection=True, box_blend=0.25`) — NEVER flat untextured Principled colors on hero props!
  - **Weathered Aerospace/Industrial Metals**: Layer 2K `metal_plate` PBR + subtle paint coat + vertical oil streaks + `Pointiness` silver edge chipping (`Metallic 0.88–1.0, Rough 0.09–0.36, Anisotropic 0.45–0.65`).
  - **Pebbled Plastic, Textiles, Tissue & Wet Coat**: VDI-30 plastic (`IOR 1.49, Noise(450–750) + Voronoi Smooth F1(1100) -> Bump 0.0005m`); weave/denim/knit (`Rough 0.72–0.95, Sheen 0.35–0.55`); leather (`Voronoi F1 350–500, Rough 0.44–0.68`); fascia/organs (`SSS 0.20–0.75, Coat 0.65–0.85, Coat Rough 0.06–0.12`, zero glossy blood pools) vs dry bone (`Rough 0.50–0.62, SSS 0.12`).
- **Baked Real Physics & Multi-Material Shatter (`src/studio_physics.py`)**:
  - Bake Bullet `RigidBody` (`kinematic_until_frame`), `Cloth`, and `shatter_mesh_voronoi` (`bake_all_simulations` — never fake `sin/cos` shatter).
  - **Shrapnel/Fracture Materials**: Assign weathered dark casing/steel to outer plate faces and glowing molten material (`shrapnel_hot`) **ONLY to sheared bevel rims** — never let `Pointiness` wash outer faces pink.

---

## 2. Photoreal Humans, Eyes, AgX Warm Skin & Real Sculpted Wardrobe (`src/mpfb_characters.py`)
- **Photoreal Eyes & Tear Meniscus**: `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False`; copy `node_tree` per actor; warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24, InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission (pupil `0.0`); camera-ray front-facing Fresnel (`0.34`) cornea; `0.8mm` lower-lid tear meniscus on ECUs + `0.42m` `AREA` catchlight (`52–62 W, diffuse 0.11–0.28, specular 1.75`).
- **Mandatory AgX Warm Skin Grading**: On copied skin `Principled BSDF` (`warm_grade_mpfb_skin`), insert `Gamma(1.16) -> HueSaturation(Hue=0.495, Sat=1.16, Val=0.84)` on `Base Color` (`Roughness = 0.44, Specular = 0.42`), `SSS Weight 0.22–0.35` (`Random Walk (Skin), Radius (1.0, 0.35, 0.20)`, `0.50–0.85` on backlit ears/fingers), plus 3D brows, micro-stubble/beards, pores, and wrinkles.
- **MPFB2 `-Y` Facing, Zero A-Pose & Real `.mhclo` Wardrobe**:
  - MPFB2 spawns facing **`-Y`** (`yaw=0° → -Y`, `yaw=180° → +Y`) — verify facing vs props/cameras.
  - Eliminate A-pose via `force_rigify_fk_arms()`, clavicle-coupled arms (`apply_arm_with_clavicle`), lowercase hand keys, or CMU `.fbx` mocap (`fetch_cmu_mocap_fbx`); apply `UnderClothes_Shrink (-0.011)` before `ARMATURE`; set `eb.use_connect = False` in `EDIT` mode.
  - Equip 100% real `.mhclo`/`.glb` garments (`ensure_makehuman_packs` — NEVER `bmesh` vests/collars/pockets); keep crown/helmet `NDC Y <= 0.88`, boom mic below eye Z.
  - **Somatic Acting**: Breathing, asymmetric blinks (`3f/5f`), eye saccades leading head turns by `4–6f`, kinetic-chain recoil, `jaw <= 14.0°` (`6.5°–9.5°` speech/gasp) + reacting witness on emergencies.

---

## 3. Diegetic Storytelling, `Goyal S Mo` In-World Branding & Pixel-Locked Subtitles
- **ZERO Floating 3D Text Plaques**: Explain mechanics through **Diegetic Visuals Only**: (1) mesh highlight pulses (`0.8–1.5s, Emission 0.8–1.8`), (2) smooth solid/beveled cutaways, (3) `TexWave` contours & glowing nerve/vascular/plasma splines, (4) diegetic hazard lamps & pressurized fracture seams, (5) bare calipers/odometers/pastel arrows ONLY when a number is essential.
- **Official Channel Branding (`Goyal S Mo` — 100% In-World 3D Only, ZERO 2D Overlay)**: NEVER burn a 2D text watermark via `.ass`/ffmpeg. Place **`Goyal S Mo`** authentically inside the 3D world via 1–2 physical markings (e.g., casing stencil `"GOYAL S MO TEST-01"`, lab wall stencil, vehicle badge, or bezel engraving).
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920` lock **`Y = 1470–1540 px`** (`NDC Y = -0.560..-0.568`), cap `56–70 px`, **Natural Sentence Case / Lowercase** (NEVER ALL-CAPS), `DejaVuSans-Bold.ttf`, **`1–4` word single-line chunks**, `#FFFFFF` fill + `3–4 px` `#000000` outline + tight shadow, zero boxes; drop `1.0s` early on silent finales.

---

## 4. Cutaways, AgX Fire/Energy VFX, Compositor & Blender 5.3 Guardrails (`src/studio_compositor.py`)
- **100% Local-Space Shaders**: Bind `TexWave`, turbulence, bump, plasma, and burn masks to `TexCoord(object=local_root).Object` (NEVER World `Geometry.Position`).
- **Cutaway Closure & High-Contrast Chambers**:
  - Prefer real solid/laminated cutaways (`Solidify + Bevel` or `studio_physics.add_live_boolean_cutaway`) or soft peepholes; use hollow Fresnel X-Ray (`pow(Facing, 3.8)`) ONLY for skeletal/fuselage overlays (`X-ray = 0.0` on Beat 6).
  - **100% Sealed Before Climax**: Cutaway doors/panels MUST smoothly close and lock back onto the hero before exterior impact/detonation beats (zero floating detached doors).
  - **Pitch-Obsidian Macro Chambers**: Seat ultra-matte dark liners (`albedo <= 0.01, Rough 0.96, Spec 0.02`) cleanly inside intense subatomic/micro cavities and hide obsolete inner parts during transition frames.
- **AgX-Calibrated Organic Fire, Plasma & Optical VFX (ZERO Toy Shaders)**:
  - **ZERO `Voronoi(DISTANCE_TO_EDGE)` on Fire/Plasma/Fuel**: It produces geometric giraffe/tile webs! ALWAYS use **2-stage domain-warped 3D organic `Noise` turbulence** on high-subdivision (`subdiv=4–5`) displaced geometry.
  - **AgX Fire Color Science**: Under `AgX - Punchy`, low-green orange/red turns salmon-pink; calibrate fire/explosion emission ramps to **molten amber-gold (`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`) + deep volcanic-black soot (`soot_cut ~0.40–0.42`)**.
  - **Optical Energy & Shockwaves**: NEVER build plastic-looking solid domes for light/radiation/shockwaves. Use bright electric-violet/cyan optical shock rings, ricocheting laser beams, branching 3D plasma arcs, and wispy feathered open-lathe condensation/dust rings strictly bounded inside their physical housing (zero casing clipping).
  - **Shadow Bypass**: Route `LightPath.Is Shadow Ray -> Transparent BSDF` on all glass (`Transmission > 0.5`), condensation rings, vapor cones (`end_fill_type="NOTHING"`, sage `Sat <= 22%`), grates, and X-ray shells.
- **AgX Optical Compositor & Blender 5.3 Traps**:
  - `16-bit PNG` (or post-AgX `8-bit PNG` on `scale>=200%`), `setup_agx_compositor` using **`scene.compositing_node_group` + `NodeGroupOutput` + `compositor_device = 'CPU'`** (NEVER 4.x `scene.node_tree` / `.glare_type`), linear-light `Fog Glow`.
  - **5.3 Traps**: Index `ShaderNodeMix` from `inputs[2],[3]` (FLOAT) / `inputs[6],[7]` (RGBA); append `mesh.materials` BEFORE `bm.to_mesh(mesh)`; use `iter_action_fcurves()` for Slotted Actions; NEVER slice `mesh.vertices[::n]`; `cycles.transparent_max_bounces >= 18`.

---

## 5. Pure-Python `*_contract.py` SSOT, Handoffs & Ray-Verified Framing QA
- **Single Source of Truth (`src/<slug>_contract.py` + `PRODUCTION_CONTRACT.md`)**: Centralize `FPS = 60, TOTAL_FRAMES, AUDIO_VERSION, BEATS, EV` (synced `±1f` to audio), world coords, and deterministic kinematics in a zero-`bpy` module shared by 3D, audio, and QA.
- **World-Space Handoffs**: Unparent transferring props/debris into World Space on exact trajectories (`0.000mm` error) + `CONSTANT` hide when exited; adaptive keyframes (`step=5`, `1–3f` at impacts, build `< 75s`).
- **Framing & Ray-Cast QA (`src/verify_framing.py` — `< 0.2s`, 100% PASSED)**: Assert every beat/sub-shot: (1) hero/eyes in `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown `NDC Y <= 0.88`; (2) all **8 bounding corners** inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= 0.72`; (3) 3D camera-to-hero ray-plane clearance + thin-lens macro DoF sharpness (`audit_macro_dof_sharpness`).

---

## 6. Day-1 Studio Audio: Real Orchestral BGM (`FluidSynth`), Real CC0/PD Foley & Voiceover (`audio/`)
- **5-File Modular Split**: `gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py` orchestrated by `generate_audio.py --rebuild-all` → `audio/output/master_audio.wav`, `voice_manifest.json`, `subtitles/subtitles.ass`.
- **Real Orchestral BGM (`gen_bgm.py` — ZERO Synthetic Oscillator Pads)**:
  - Compose a real multi-track MIDI score matched to the episode's genre (e.g., Contrabass, Cello ostinato, Tremolo Strings, Violins, French Horns, Brass, Choir, Timpani, Taiko) and render via **`fluidsynth` + `/usr/share/sounds/sf2/FluidR3_GM.sf2`** + concert-hall stereo reverb.
  - Cache the rendered score as portable `audio/samples/bgm_<slug>.ogg` (~500 KB) so Colab/Modal/CI rebuild deterministically without needing the 142 MB SoundFont.
  - Enforce a crisp **`250–400 ms` true digital BGM silence (`peak = 0.00000`)** across `EV["bgm_silence_start"]..EV["bgm_resume"]` right before the climax swell.
- **Real CC0/PD Foley Engine (`src/studio_sfx_engine.py` + `assets/sfx_library/` — ZERO Synthetic `sin/randn` Toy SFX)**:
  - **HARD LAW**: NEVER synthesize primary Foley with raw `np.sin()` / `np.cos()` / `rng.standard_normal()` / `randn`! ALWAYS import `src/studio_sfx_engine.py` (`place_foley`, `place_layered`, `place_bed`) drawing from the **64 genuine recorded CC0 1.0 studio WAVs** in `assets/sfx_library/` (gunshots, cannons, latches, hydraulics, explosions, glass shatters, fire, water, taser arcs, jet/rocket roars, parachute cracks, airbag blasts, body thuds) locked **`±1f` (`16 ms`)** to `EV`. Every `gen_sfx.py` MUST pass `studio_sfx_engine.audit_sfx_script()` with **0 violations**.
- **Voiceover (`gen_voice.py`) & `@zackdfilms` Broadcast Mastering (`master_zackd_mix`)**:
  - `en-US-BrianNeural` (`edge-tts`); NEVER hard-slice (`[:max_samples]`) — use comma phrasing + `atempo <= 1.12x` + `120–220 ms` pre-twist breath + vocal EQ (`+2 dB @ 120 Hz`, `+2.5 dB @ 3.2 kHz`, de-ess). Never touch an already-approved voiceover when upgrading visuals/BGM/SFX.
  - Master via `studio_sfx_engine.master_zackd_mix`: forward punchy SFX (`0.84x`, NO dulling vocal-pocket EQ carve on SFX, gentle `-1.2 dB` speech duck), `-9.5 dB` BGM sidechain duck + BGM vocal-pocket EQ, **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBFS`**, `AAC 320k @ 48 kHz`.

---

## 7. Native 4K Rendering (`SageMaker` + `Colab CLI` + `Modal`), Fast-QA & Delivery (`src/colab_render_runner.py`, `src/studio_modal.py`)
- **Primary Cloud Renderers**:
  1. **Amazon SageMaker Turbo GPU (`src/sm_turbo_runner.py` + ECR `studio-blender53-gpu:latest`)**:
     - **Split-Channel S3 Architecture**: Heavy static assets (`hdris`, `blendkit`, `textures_ph`, `hra_organs`) stay permanently on S3 (`bundles/static_assets_v1.tar.gz`); per-run bundles pack **code+audio only (~300 KB–3 MB, `< 2s` upload)**!
     - **ZERO Local CPU Cycles Renders Law**: NEVER run local CPU Blender Cycles renders inside subagents (wastes 8–12 min fighting over CPU cores). Subagents run ONLY fast local checks (`compileall` + `audit_animation_scene.py` + `verify_framing.py` + 3s `--dry-run`); render ALL visual QA frames together on **Warm AWS Multi-GPU**!
     - **Multi-GPU Pool (10 Live GPUs across 4 Instances)**: `ml.g6.12xlarge` (`4× L4` = 8 OPTIX workers, ~45s QA / ~75s 720p24) + `ml.g5.12xlarge` (`4× A10G` = 8 workers) + `ml.g6.8xlarge` (`1× L4`) + `ml.g5.8xlarge` (`1× A10G`). Use `KeepAlivePeriodInSeconds=900` Warm Pool ONLY during active QA loops (`~15s` re-QA boot), and **`0` KeepAlive** on all final 720p/4K renders (`$0` idle verified).
  2. **Colab CLI (`colab` + `src/colab_render_runner.py`)**: Supports `--mode 4k` (`2160×3840 @ 60fps`), `1080p`, `720p`, and subframe-accurate `--fps 24` (`--render-fps`, zero audio/sub drift). Uses RT-core `OPTIX + OIDN_GPU=1` (`L4`: 2w, `G4`: 3w, `T4`: 1w), `chunk_XXX.mp4` checkpoints, and **always `colab stop` immediately after SHA-256 verification**.
  3. **Modal Turbo (`src/studio_modal.py` / `.github/workflows/render-episode-4k.yml`)**: `gpu=["RTX-PRO-6000", "L40S"]` (`scaledown_window=15`, NEVER non-RT `A100/H100/B200`), `workers=10`, interleaved striping, post-AgX `8-bit PNG` + `adaptive_threshold=0.032` (`12 spp`).
- **Finishing & 1-Click Delivery (ZERO Git Branch MP4 Bloat)**: Encode `scale=2160:3840:flags=lanczos`, `unsharp=5:5:0.45:5:5:0.0`, `libx264 -preset fast, High@L5.2, CRF 15, yuv420p, AAC 320k @ 48 kHz, +faststart`. **NEVER push MP4 videos to Git branches** — deliver via **Amazon S3 presigned URL** (primary) or **GitHub Releases** (`gh release`) + `UserFacing: true` `.url.json` card.

---

## 8. Strict `1 Agent = 1 Focused Task` & Hard `<= 350 Lines/File` Modularity Law
- **HARD `<= 350` LINES/FILE CAP (ZERO EXCEPTIONS)**: **NO episode file (`src/*.py`, `audio/*.py`, `render_on_modal.py`, `*.md`) may exceed `350` lines!** Split heavy modules cleanly (`*_materials.py` + `*_mat_vfx.py`; `hero_shell.py` + `hero_stages.py` + `hero_vfx.py`).
- **1 Agent = 1 Role**: Never combine 2–3 roles in one subagent. Split cleanly across non-overlapping `<350`-line files bound by `*_contract.py`: (1) `*_contract.py + PRODUCTION_CONTRACT.md`, (2) `*_materials.py` / `*_mat_vfx.py`, (3) `*_env.py`, (4) `hero_*.py`, (5) `characters.py`, (6) `cinema_camera.py + verify_framing.py`, (7) `gen_voice.py`, (8) `gen_subtitles.py`, (9) `gen_sfx.py`, (10) `gen_bgm.py`, (11) `generate_audio.py + build_*_scene.py`.
- **5-Stage Specialist Director Roster (Mandatory for All New Episodes)**:
  1. **`real-asset-scout`**: Hunts real scanned/sculpted `.glb`/`.stl` models & 2K/4K PBR maps (`Blendkit`/`PolyHaven`/`NIH HRA`/`Z-Anatomy`/`Printables`/`NASA`) and stages compact episode assets in `episodes/<slug>/assets/` BEFORE geometry coding.
  2. **`gunsmith-anatomy-director`** *(Read-Only Pre-GPU Gate)*: Audits `--dry-run` firearm/cartridge proportions (solid CNC wall-thickness cutaways, zero skeleton/birdcage rings), `0` BVH collisions, `100%` camera-to-hero raycast clearance, and zero banana-peel hair/business suits BEFORE GPU QA.
  3. **`motion-physics-director`**: Directs one-take 9:16 camera choreography, shallow bokeh, ballistic slow-mo ramps, expressive faces, and YouTube-safe `@zackdfilms` comedic ragdoll reactions (zero pitch-black void).
  4. **`viral-hook-audio-director`**: Audits `0–3s` Word-1 hooks, waveform-locked subtitles, orchestral FluidSynth BGM (`0.00000` climax silence), `±1f` Foley/ragdoll sync, and `-14.0 ± 0.15 LUFS` mastering.
  5. **`zackd-qa-director`** *(Read-Only Pixel Gate)*: Pure `@zackdfilms` Full-HD pixel audit looping until `VERDICT: APPROVED`.

---

## 9. Mandatory 5-Gate QA, Pure `@zackdfilms` QA Director Loop & Roadmap Shipping
Pass ALL 5 gates before any full render:
1. `python -m compileall -q src audio` + `audit_animation_scene.py` (`0 FAIL`, all files `<= 350` lines).
2. `verify_framing.py` (`100% PASSED`) + 3s Blender `--dry-run` (ZERO local CPU Cycles renders inside subagents!).
3. Live `0.25s` `ffmpeg` burn-in dry-run (`subtitles.ass` + `subtitles/fonts/` + `master_audio.wav`).
4. Audio & sync audit (`src/studio_voice_sync.py`): `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, `±1f` `EV` sync, waveform-anchored zero-drift 1–3 word subs, `rate <= +18%`, `atempo <= 1.08`, `250–400ms` exact `0.00000` climax BGM mute.
5. **Independent Pure `@zackdfilms` QA Director Loop (`zackd-qa-director` on Warm SageMaker FHD QA)**:
   - Render Full-HD (`1080×1920, 20 spp`) QA grids on Warm `ml.g6.12xlarge` (`4× L4`), then invoke read-only **`zackd-qa-director`** calibrated strictly to **100% pure `@zackdfilms`** gritty photoreal science/mechanics/medical cutaway realism (ZERO cartoon/Pixar style).
   - Every episode MUST receive **`VERDICT: APPROVED`** before final `720p24`/`4K60` rendering; any `REJECTED` episode loops through Fix Engineer -> 15s Warm re-QA -> `zackd-qa-director` re-review until `APPROVED`.
   - **User QA Presentation Standard (ALWAYS)**: Deliver QA frames inline via a **compact (`<= 390px` desktop / `<= 450px` mobile, `<= 250 KB`, Tailwind + theme vars) interactive spotlight `<agent-embed>`** (`← Prev / Next →` + thumbnail switcher, registered via native edit) **+ a flat `UserFacing: true` Markdown artifact** showing a **labeled poster grid + all individual full-res stills directly**.
- **Pre-Push & Roadmap ([`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md))**: Clean `*_stem.wav` & `__pycache__`, write episode `README.md`, keep `AGENTS.md < 23.5 KB`. On `"next video"`, pick the first `⬜ TODO` row, mark `🟡 IN PROGRESS` at start and `✅ 4K` on verified Native 4K delivery.
