# AGENTS.md — 3D Science & Action Short Playbook (V23 Studio Production Standard)

Studio engineering, look-dev & QA playbook for **`Goyal S Mo`** viral 9:16 3D Shorts (`Blender 5.3.0` Cycles OPTIX + `AgX - Punchy`, native 720p30 fast delivery & Direct Native 4K `2160×3840 @ 60 fps`).
- **MANDATORY FIRST READS (Any New Chat)**:
  1. [`PROGRESS_AND_HANDOFF.md`](PROGRESS_AND_HANDOFF.md) + `python3 scripts/progress_status.py` (exact current episode, status, and next step).
  2. **8-Skill Studio OS (`skills/*/SKILL.md`)**: [`blender-cinema-animation`](skills/blender-cinema-animation/SKILL.md) (motion/rig/physics), [`blender-photoreal-mastery`](skills/blender-photoreal-mastery/SKILL.md) (skin/eyes/hair/cloth/sets/metals/liquids/ballistics), [`cinema-audio-mastery`](skills/cinema-audio-mastery/SKILL.md) (4-layer Foley/Pro BGM/VO/spatial/-14 LUFS), [`cinema-camera-mastery`](skills/cinema-camera-mastery/SKILL.md) (9:16 optics/Bullet-Cam/diopter/Bullet-Time), [`cinema-lighting-mastery`](skills/cinema-lighting-mastery/SKILL.md) (Kelvin/Gobos/shafts/AgX/Halation/grain), [`viral-storytelling-direction`](skills/viral-storytelling-direction/SKILL.md) (hooks/twists/climaxes/subs), [`character-acting-performance`](skills/character-acting-performance/SKILL.md) (FACS/cascades/forearm-twist/SDF grips), [`studio-3d-qa-and-cloud-pipeline`](skills/studio-3d-qa-and-cloud-pipeline/SKILL.md) (76-pt + 5s 100%-Frame QA/P1–P5/AWS L4/CDN).
  3. [`docs/SHORTS_SCRIPT_CHECKLIST.md`](docs/SHORTS_SCRIPT_CHECKLIST.md) (15-point objective YES/NO script gate), [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](docs/SHORTS_3D_QA_CHECKPOINTS.md) (76-point objective YES/NO QA gate), and [`assets/README_ASSET_BANK.md`](assets/README_ASSET_BANK.md) (reusable master `.blend` bank).
*(Shared toolkit: `src/asset_bank.py`, `src/studio_animation.py`, `src/studio_camera_presets.py`, `src/studio_mocap_lipsync.py`, `src/studio_rig_ik.py`, `src/studio_vfx.py`, `src/studio_v7_headhole.py`, `src/studio_framing_qa.py`, `src/studio_audio_dsp.py`, `src/studio_sfx_engine.py`, `src/studio_pro_bgm.py`, `scripts/qa_full_video_5s.py`. Keep `AGENTS.md < 23.5 KB`.)*

---

## 0. Research-First, Objective Script Gate, Animatic-First & 9:16 Camera Craft
- **Research & Asset Bank First (ZERO Code/3D Before Research)**:
  1. **Verified Science & History**: Confirm exact physics, range tests, dimensions, and failure chains — zero myths or invented numbers.
  2. **Reusable Asset Bank First (`src/asset_bank.py`)**: Reuse our locked studio masters before building from scratch:
     - **Default Hero Gun**: `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` custom ZEV/TTI Glock 9mm via `load_goyal_glock()`) — **permanent default gun across gun shorts** unless a specific caliber/weapon is required by the topic.
     - **Hero Character**: `assets/goyal_hero_master.blend` (75k verts, 197 bones, 20 FACS, groomed hair).
     - **Studio Set**: `assets/dollar_bill_studio_setup.blend` (lighting, AgX compositor, bill stack & X-ray lens rig via `load_dollar_studio()`).
     - For new props, query real `.blend`/`.glb`/`.mhclo`/`.stl`/`.exr` via `src/cc0_assets.py` (`blendkit|polyhaven|ambientcg|hra|nasa|printables|icosa|hdrmaps|sketchfab`). **ZERO-BOXY-`bmesh` LAW**: NEVER build blocky `bmesh` toys for guns, humans, clothes, vehicles, or organs.
  3. **Surprising Insight**: Distill the #1 counter-intuitive mechanism driving the `0–3s` hook, mid-video pivot, and Money-Shot.
- **Objective Script Gate ([`docs/SHORTS_SCRIPT_CHECKLIST.md`](docs/SHORTS_SCRIPT_CHECKLIST.md) — `15/15 YES`)**:
  - `55–80 words` (`~18–28s` @ ~3 wps), `<= 12w` Frame-1 action hook (ZERO meta intros like *"How does..."* / *"Movies act like..."*), `<= 15w/sentence`, plain 12-year-old English, verified science, clear mid-video pivot, deadpan payoff/loop (`<= 1.5s` hold, zero CTA), and TTS-timed with `en-US-BrianNeural` before locking.
- **Animatic-First Workflow (Catch Camera/Timing P0s Before Look-Dev)**:
  - Lock VO timestamps first → build grey-shader scene with real cameras, grounded props & motion → render a fast **Modal GPU EEVEE Full-HD 30fps animatic** (~2–4 min) → verify zero black frames/camera crashes/floating props and get user timing approval **before** heavy look-dev.
- **Continuous World & 9:16 Camera Grammar (`cinema_camera.py`)**:
  - **3-Shot Hook (`0–5s`)**: `1A (0.0–1.3s)` live Frame-1 action (`65–105mm, f/1.8–2.2`) → `1B (1.3–3.2s)` front-3/4 stakes → `1C (3.2–5.0s)` impact/pivot.
  - **Single-Scene Continuous World**: Explain everything inside the **same 3D world** (live motion → slow-mo/rewind → in-place X-ray cutaway → pull back to payoff; zero void teleports).
  - **Cadence & Optics**: Visual change every `1.5–4s`, 180° Axis, 6-blade bokeh (`configure_cinema_dof`), `use_motion_blur = True` (`shutter = 0.35–0.50`; `0.55–0.65` projectiles), spring recoil shake. `Lens Distortion = 0.0` (`<= 0.002` faces; `0.004–0.008` wide action only).
  - **0ms Gunfire, Collinear Aim, Zero-Gap Bullet-Cam & 144-Seg Ribbed Hero Bullet DNA (`src/studio_bullet_cinema.py`)**: Enforce **Exact Collinear Gun-to-Target Alignment** (`<= 1mm` bore-axis ray error, `0` cut smear on Bullet-Cam cut, `p20_v6_act1_ray.py` pattern). Keep `0.00..0.48s` speech-free for `0ms`-attack gunfire; **NEVER hold a static still camera on an empty gun after firing!** Follow `S3-01` V38 DNA: `f=1..12` (`0.20s`) punchy Glock fire + spring recoil kick `k1` + brass eject → `f=12..22` (`0.17s` smooth whip-blend) → `f=22..end` locked rear-3/4 **Hero Bullet-Cam Chase** (`d(cam-bullet)/df == 0`, bullet crisp at `NDC X ~ -0.22`, target looming in bokeh); same `10f` whip-chase on Shot 2! Always use the **144-seg 3-groove ribbed golden-copper FMJ Hero Bullet** (`1.38×` open-air flight, smooth `1.00×` in tight X-rays) + 3 light-linked glossy bullet rims + Glock glossy `SpecStrip`, `LayerWeight(Facing)^3.8` subtle trailing slipstream (`0.0` veil over bullet), dynamic `0.22–0.45m` orbital dollies on non-chase beats, `-4.5°` banked roll on rewinds, and damped spring impact shakes on hits/slams/stops.
- **4 Lighting Modes + Mandatory 4K `.exr` HDRI IBL (`cc0_assets.apply_hdri_world`)**:
  - Always light metals, eyes, glass, and rooms with real 32-bit `.exr` HDRIs (`kloofendal_48d_partly_cloudy_puresky`, `kloppenheim_06_puresky`, `studio_small_09`, `hospital_room_2`).
  - **Mode A (Teal Cyclorama)**: Matte teal `linear (0.016, 0.210, 0.286)` vs warm hero; gate bright skies via `LightPath.Is Camera Ray`.
  - **Mode B (Clinical OR)**: `p50 = 0.62–0.72, p05 >= 0.28`, `hospital_room_2.exr` + `6000K` softbox + powder-blue bounce + `8000K` fill.
  - **Mode C (Outdoor / Architectural)**: 4K `.exr` sky + crisp `0.6°–1.2°` sun vs `2600–3400K` practicals, sculpted terrain + 2K/4K PBR. Zero muddy grey `Principled Volume` haze blobs; continuous deep subsea gradients underwater.
  - **Mode D (Nocturnal / Space / Macro)**: `2000–2900K` warm practical pools vs deep cool shadows (`sRGB 6,9,20`) or `#020202` space + **constant hero key/rim light** (hero/gun MUST stay clearly lit after muzzle flash dies!).

---

## 1. Real 3D Assets, Cinema PBR, Machined Detail & Physics (`src/cc0_assets.py`, `src/studio_physics.py`)
- **Asset Sources (Zero-Key Headless Cached)**: Blendkit Free API (`load_blendkit_model`/`material`, strips stray `CAMERA`/`LIGHT`), Poly Haven (`load_polyhaven_model`), Printables `.stl`, Icosa, NIH HuBMAP HRA, Z-Anatomy, NASA 3D, Smithsonian 3D. **Blocked**: `ihdri.com`, `freepbr.com`, `rigmodels.com`, `readyplayer.me`, `sharetextures.com`.
- **Precision Geometry Standard**: Smooth `>= 24×48` shells (`>= 64`-seg macro rims), watertight wall thickness (`Solidify + Bevel`, `0.5–3mm, segs=2–3`), zero destructive `clip_pred` open holes, zero floating unsupported props, soft goods (pillows/duvets/cloth) sculpted plush with real folds & contact (never rigid flat boards or hollow tubes).
- **Day-1 Cinema PBR (`cc0_assets.build_pbr_material`)**: Real 2K/4K Albedo/Roughness/NormalGL/AO/Metallic maps (`box_projection=True, box_blend=0.25`) — NEVER flat untextured colors on hero props or bunker-concrete walls in bedrooms.
  - **Banned Anti-Patterns**: Never put `ShaderNodeTexBrick` on hulls; mask `Pointiness` with high-contrast noise; never set `visible_glossy=True` or `visible_transmission=True` on large `AREA` lights facing glass/water/matte hulls; never let a `200W+` `visible_glossy=False` diffuse floodlight wash black polymer (`lin 0.010..0.015`).
  - **Surface Targets**: Metals (`Metallic 0.88–1.0, Rough 0.09–0.36, Aniso 0.45–0.65`); VDI-30 polymer (`IOR 1.49, Noise+Voronoi -> Bump 0.0005m`); textiles (`Rough 0.72–0.95, Sheen 0.35–0.55`, 2K fabric weave); tissue (`SSS 0.20–0.75, Coat 0.65–0.85, Coat Rough 0.06–0.12`); dry bone (`Rough 0.50–0.62, SSS 0.12`); liquids (`Transmission 0.90+, Rough 0.02–0.06`, `VolumeAbsorption`).
- **Baked Real Physics (`src/studio_physics.py`)**: Bake Bullet `RigidBody` (`kinematic_until_frame`), `Cloth`, and `shatter_mesh_voronoi` (`bake_all_simulations`). Molten glow ONLY on sheared bevel rims.

---

## 2. Photoreal Humans, Pre-Baked MPFB `.blend`, Eyes & Wardrobe (`src/mpfb_characters.py`)
- **Mandatory Pre-Bake Law**: Cloud Docker has NO `mpfb` addon. Pre-bake actors locally into `.blend` (`assets/goyal_hero_master.blend` or `episodes/<slug>/assets/<actor>.blend`, NEVER `.glb` — breaks `.mhclo`!) and append via `bpy.data.libraries.load`.
- **Jet-Black Eyes & Warm Skin**:
  - `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False`. **Pure Jet-Black Pupil Law**: Always splice a pure-black `Diffuse(0,0,0)` pupil bypass on cornea mix, drop inner `Specular=0.02`, outer cornea `LayerWeight.Blend <= 0.06` (`Roughness=0.005`), warm ivory sclera `(0.95, 0.92, 0.89)`, `1.75x` dark lashes, and an **off-axis 10:30 Eyes-Only Light-Linked pinpoint catchlight** (`95W, size=0.032m` — never dead-center over pupil).
  - `warm_grade_mpfb_skin`: `Gamma(1.16) -> HueSat(0.495, 1.16, 0.84)`, `Rough 0.44, Spec 0.42`, `SSS 0.22–0.35` (`Random Walk (Skin)`), 3D brows, pores/stubble.
- **Rigging, FACS, Hair & Wardrobe Laws**:
  - MPFB2 spawns facing **`-Y`** (`yaw=0° → -Y`); `+eye_p` looks DOWN, `-eye_p` UP. **FACS Lower-Lid Trap**: Keep `CheekSquint=0, EyeWide=0.22` on grins so lower lids don't hide irises. Kill A-pose (`force_rigify_fk_arms()`, clavicle coupling), `eb.use_connect = False`, zero hand/arm pass-through into props and zero air-grabbing.
  - **Hybrid Collar & Hair**: Blend side collar clearance (`r>=72mm`) → rear-neck hug (`r=58mm`) via `smoothstep(y)` + lift inner-shirt `Backfacing` floor (no rear shark-fin or black shoulder voids); loose natural fabric folds (no painted-on wetsuit sleeves); hair sheen/strand breakup (never a solid pitch-black helmet) + smoothly tapered sideburns (`rad 0.18->0.05`); crown `NDC Y <= 0.88`, somatic blinks (`3f/5f`), `jaw <= 14°`, distinct facial acting on every beat (no >2s statue freeze, avoid 90° profiles when showing eye reactions).

---

## 3. Diegetic Storytelling, `Goyal S Mo` In-World Branding & Pixel-Locked Subtitles
- **ZERO Floating 3D Text Plaques**: Explain mechanics diegetically (glowing part highlights, beveled cutaways, `TexWave`/fiber splines, bare calipers only when a number is essential).
- **Official Branding (`Goyal S Mo` — 100% In-World 3D Only, ZERO 2D Overlay)**: Physically embossed/stenciled on the hero gun/prop (already baked on `goyal_zev_glock_master.blend`), unclipped inside `|NDC X| <= 0.82`, neutral matte finish. Verify all in-world text/clocks are properly oriented (never mirrored).
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920` lock `Y = 1470–1540 px` (`NDC Y = -0.560..-0.568`), `56–70 px`, **Natural Sentence Case** (NEVER ALL-CAPS), `DejaVuSans-Bold.ttf`, **`1–4` word single-line chunks**, `#FFFFFF` fill + `3–4 px` `#000000` outline, zero boxes; drop `1.0s` early on silent finales.

---

## 4. Cutaways, Shock Climax, AgX VFX & Blender 5.3 Guardrails (`src/studio_compositor.py`)
- **100% Local-Space Shaders**: Bind `TexWave`, turbulence, bump, plasma, and burn masks to `TexCoord(object=local_root).Object` (never World `Geometry.Position`).
- **Cutaways, X-Ray & Glass**:
  - **Prefer 100% opaque solid beveled CNC mechanical cutaways over translucent X-ray shells** wherever physical internals tell the story better (`p21_v7_teardown.py`), matching exterior material 1:1; calibrate macro cavity lights to **`1.6–2.4W`** (NEVER `16–24W` `+4 EV` overexposure wash!). **Fill cutaway/X-ray interiors with real material** (e.g., layered cotton batting/tissue — NEVER empty pitch-black voids, ghost vertical slivers, or bezel rim leaks).
  - Route `Backfacing -> Transparent` on single-sided X-ray decks/hulls; use TIR-proof `Transparent + Fresnel Glass` + `LightPath.Is Shadow Ray -> Transparent BSDF` on stacked glass, shock rings, vapor cones, grates, and X-ray shells.
- **V7 Realistic 3D Forehead Bullet Hole (`src/studio_v7_headhole.py`) & Shock Climax**:
  - Trim 4s filler endings; trigger a dead-center bone-locked 64-seg 3D see-through forehead tunnel (`ched`) + organic noise-feathered cutout + **centered straight-back recoil** (NEVER sideways slump off frame edge!) + adaptive `38..68mm` close-up raycast clamp (`motion_blur_position='START'`) + `18W` flash (zero face whiteout) + fine sparks + curling smoke while keeping payoff props visible.
- **AgX Organic Fire, Smoke & Particles**:
  - Zero `Voronoi(DISTANCE_TO_EDGE)` on fire/plasma; zero opaque hard-edged fireballs or smoke boulders. Use multi-shell feathered transparency (`abs(dot(N,I))^2.1 * domain_warped_noise` + `shadow_bypass`) with molten amber-gold ramps (`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`), core emission `6–14`, `soot_cut ~0.42–0.48`.
  - Thin Fresnel shock rings (`alpha <= 0.10–0.22`); organic barbed/fibrous particles (never smooth spheres or plastic paper strips).
- **Blender 5.3 Traps**: `setup_agx_compositor` uses `scene.compositing_node_group` + `NodeGroupOutput` + `compositor_device = 'CPU'`; index `ShaderNodeMix` from `inputs[2],[3]` (FLOAT) / `inputs[6],[7]` (RGBA); append `mesh.materials` BEFORE `bm.to_mesh(mesh)`; use `iter_action_fcurves()`; NEVER slice `mesh.vertices[::n]`; `cycles.transparent_max_bounces >= 18`.

---

## 5. Pure-Python `*_contract.py` SSOT, Handoffs & Ray-Verified Framing QA
- **SSOT (`src/<slug>_contract.py` + `PRODUCTION_CONTRACT.md`)**: Zero-`bpy` module holding `FPS = 60, TOTAL_FRAMES, AUDIO_VERSION, BEATS, EV, QA_HERO_FRAMES`, VO-derived timestamps, and deterministic kinematics shared by 3D, audio, and QA.
- **World-Space Handoffs**: Unparent transferring props/debris into World Space + `CONSTANT` hide when exited; adaptive keyframes (`step=5`, `1–3f` at impacts).
- **Framing & Raycast Gate (`verify_framing.py` — `< 0.2s`, 100% PASS)**: Assert every beat: (1) hero/eyes in `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown `NDC Y <= 0.88`; (2) all 8 bbox corners inside `|NDC X| <= 0.86`; (3) raycast camera-to-hero clearance (zero camera-inside-mesh or foreground pass-through).

---

## 6. Broadcast Audio: Commercial Pro BGM, Real CC0 Foley & VO (`audio/`)
- **5-File Split**: `gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py` orchestrated by `generate_audio.py` → `audio/output/master_audio.wav`, `voice_manifest.json`, `subtitles/subtitles.ass`.
- **Commercial YouTube-Safe Pro BGM (`src/studio_pro_bgm.py` + `gen_bgm.py`)**: **Mixkit Free License studio tracks** via `src/studio_pro_bgm.py` are the primary default (replacing robotic GM FluidSynth MIDI). Enforce **ZERO continuous background hiss/room-tone noise beds (`0.00000` digital silence floor)** and exact `250–400 ms` digital silence (`peak = 0.00000`) at climax.
- **100% Real CC0 Foley (`src/studio_sfx_engine.py` + `assets/sfx_library/`)**: NEVER synthesize primary Foley with `np.sin()` / `np.cos()` / `randn`! Draw exclusively from the 64 studio WAVs locked `±1f` (`16 ms`) to `EV`. Must pass `audit_sfx_script()` with **0 violations**.
- **VO & Mastering (`master_zackd_mix`)**: Preserve approved `en-US-BrianNeural` (`edge-tts`) VO (never hard-slice; use `--sfx-only` on re-mixes). Master to **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.65 dBTP`**, `0.00000` silence floor, **VO `>= +6 dB` above SFX** (`voice_gain=1.15, sfx_gain=0.55`, `-7.5 dB` speech-triggered duck + `300–3400 Hz` vocal carve, `-10.5 dB` BGM duck), `AAC 320k @ 48 kHz`. Delete temporary `*_stem.wav` after mastering.

---

## 7. Cloud GPU Rendering (Modal Dual QA + AWS SageMaker 720p/4K60) & Delivery
- **Hard Quota Law (`Modal <= 10 GPUs` | `AWS <= 4 GPUs, KeepAlive=0`)**:
  - **Modal Dual QA (`<= 10` GPUs)**:
    - **Stills (4 GPUs):** ~71 Full-HD **Cycles** stills (`16 spp` OptiX: every `0.5s` + action peaks + 3 subtitle burn-ins, ~2–3 min).
    - **Motion Preview (6 GPUs):** **Modal GPU EEVEE Full-HD 30fps** (every 2nd frame of 60fps = 720f for 24s, ~2–4 min; test 1 EGL frame first, fallback Cycles 30fps if needed; NEVER 24fps uneven judder!).
  - **AWS SageMaker Finals (`ap-southeast-2`, ECR `studio-blender53-gpu:latest`, bucket `sagemaker-ap-southeast-2-444127970371`, `KeepAlive=0` = `$0` idle)**:
    - **720p30 4-Shard (`native 720×1280 @ 36 spp`)**: `python3 scripts/run_720p_aws_fast.py <slug> <builder> <tag> --shards 4 --fps 30 --samples 36 --total-src <N> --audio <wav> --subs <ass>` (supports `--resume-stitch`).
    - **Direct Native 4K60 (`2160×3840 @ 60 fps`, `14 spp`, `use_persistent_data=True`, `518px` 4K vignette blur, zero FFmpeg `scale`/`unsharp` halo, `CRF 15 High@L5.2`)**: 4 speed-weighted shards via `src/sm_turbo_4k.py` / `scripts/run_v7_4k60_queue.py` (`<= 4` AWS GPUs, `KeepAlive=0`).
  - **ZERO Local CPU Renders Law**: Local VM has only 2 CPU cores and NO GPU! NEVER run local CPU Cycles OR local CPU EEVEE renders. Local Blender `--background` is ONLY for `<1s` read-only node/vertex/raycast diagnostics & `.blend` packing.
- **Delivery & Git Hygiene**: Deliver MP4s via CloudFront CDN (`https://d3o5oj0m014z9c.cloudfront.net/<slug>/<file>.mp4`, Dist `EIW3WIOCAI1UN`, `HTTP 206`) + mandatory **CloudFront cache invalidation (`EIW3WIOCAI1UN`, wait `Completed`)** on every overwrite + `UserFacing: true` `.url.json` card. NEVER commit MP4s, `*_stem.wav`, `*.blend1`, or `>20 MB` `.blend` dumps to Git.

---

## 8. Modularity (`<= 350` Lines/File) & Parallel Multi-Agent Execution
- **PERMANENT PARALLEL MULTI-AGENT LAW (ZERO Solo Multi-File Coding)**: Always orchestrate **5–6 parallel subagents** in 1 turn (1 agent = 1 focused area: Contract/Framing, Env/Mats, Gun/Props, Stack/Physics, X-Ray/VFX, Character/Acting, Audio/Subs). Keep active subagents `<= 20`; kill finished agents only after reading their compact `<= 10`-line report (keeps main context lean!).
- **HARD `<= 350` LINES/FILE CAP**: NO episode file (`src/*.py`, `audio/*.py`, `*.md`) may exceed `350` lines.
- **Specialist Agents (`.agents/agents/`)**: `real-asset-scout`, `gunsmith-anatomy-director`, `motion-physics-director`, `viral-hook-audio-director`, `viral-script-director`, `zackd-qa-director`.

---

## 9. Objective 76-Point QA Loop, 100%-Frame 5s Chunk QA & Continuity
- **Pre-QA Gates (0 GPU, must 100% PASS before Modal boot)**:
  1. `python3 -m compileall -q src audio` + `audit_animation_scene.py` (`0 FAIL`, all files `<= 350L`).
  2. `verify_framing.py` (`100% PASS`) + `<1s` local Blender raycast/contact/light probe (camera clearance, hand-vs-prop intersection, post-flash lighting, pupil bypass, frustum spark scan).
  3. Live `0.25s` `ffmpeg` subtitle burn-in dry-run + audio audit (`0` synth Foley, `-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `VO >= +6 dB`, `0.00000` noise floor & climax silence).
- **Dual Modal QA, 100%-Frame 5s Chunk QA & Objective YES/NO Swarm**:
  - **Mandatory 100%-Frame 5-Second Chunk QA (`scripts/qa_full_video_5s.py`)**: Extract & visually inspect **EVERY 5-second contact sheet + peak PNGs across 100% of frames** (catches inclusive `f=TOTAL_FRAMES` visibility pops like `STACK_DROP_FRAME = TOTAL_FRAMES + 5`, `+4 EV` macro wash, and close-up edge clipping) + mandatory **CloudFront cache invalidation (`EIW3WIOCAI1UN`, wait `Completed`)** before re-QA on every overwrite.
  - **Automated Motion Checks (`~30s`)**: Check all 720 motion frames for black/blank frames (`C1`), >2s face freeze (`E2`), sudden frame pops (`A7`), audio/flash sync (`±1f`), subtitle sync, and final loudness.
  - **PNG-Only Parallel Vision Swarm (`~30s`, `view_file` ONLY — zero code/shell)**: Spawn parallel Vision agents (3–4 PNGs/agent + **1 reference 10/10 frame** + [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](docs/SHORTS_3D_QA_CHECKPOINTS.md)). Separate 2 agents inspect 8-frame **motion strips** (motion ONLY, never EEVEE shader look). Return strict `FRAME | ID | YES/NO | LEVEL | 1-LINE FIX`.
  - **0.8s Local Probe-Before-Fix & `qa_log.json`**: Log every round's failures in `qa_log.json` (never repeat the same mistake). Before editing any failure, confirm root cause with a `<1s` local Blender probe, edit strictly failing frames (protect locked frames), and re-QA failing frames + affected motion strip only.
  - **Approval & Honest Per-Pillar Report**: Issue **`VERDICT: APPROVED` ONLY at `0 × P0` and `0 × P1`** across all 76 checkpoints, AND report an honest per-pillar scorecard across all 7 pillars (Script, Direction, Sound, Camera & Framing, Actions & Physics, Expressions & Acting, Visual Look-Dev & Lighting) — NEVER inflate scores when defects remain.
- **Pre-Push Continuity**: Clean `*_stem.wav`, `*.blend1`, `__pycache__`, keep `AGENTS.md < 23.5 KB`, update [`PROGRESS_AND_HANDOFF.md`](PROGRESS_AND_HANDOFF.md) + [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md), commit & push cleanly so ANY new chat can resume in 1 second.
