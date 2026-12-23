# AGENTS.md — 3D Science & Action Short Playbook (V20 Studio Production Standard)

Studio engineering, look-dev & QA playbook for **`Goyal S Mo`** viral 9:16 3D Shorts (`Blender 5.3.0` Cycles + `AgX - Punchy`, 720p24 fast delivery & Direct Native 4K `2160×3840 @ 60 fps`). **MANDATORY**: Before writing motion, camera, rig, physics, or scene code, read [`skills/blender-cinema-animation/SKILL.md`](skills/blender-cinema-animation/SKILL.md) (shared toolkit: `src/studio_animation.py`, `src/studio_camera_presets.py`, `src/studio_mocap_lipsync.py`, `src/studio_rig_ik.py`, `src/studio_vfx.py`, `src/studio_framing_qa.py`, `src/studio_audio_dsp.py`, `src/studio_sfx_engine.py`). Check [`PROGRESS_AND_HANDOFF.md`](PROGRESS_AND_HANDOFF.md) + `python3 scripts/progress_status.py` before resuming multi-episode work. *(Keep `AGENTS.md < 23.5 KB`.)*

---

## 0. Research-First, Zero-Clone DNA, Direct Script & 9:16 Camera Grammar
- **Research & Multi-Catalog Asset Discovery First (ZERO Code/3D Before Research)**:
  1. **Verified Science & History**: Confirm exact physics, dimensions, failure chains, and right-hand-rule / kinematic directions — zero myths.
  2. **Real Assets First (`src/cc0_assets.py`)**: Query real `.blend`/`.glb`/`.mhclo`/`.stl`/`.exr`/`.fbx` first (`blendkit|polyhaven|ambientcg|hra|nasa|printables|icosa|hdrmaps|sketchfab`). **ZERO-BOXY-`bmesh` LAW**: NEVER build blocky `bmesh` primitives for humans, clothes, gear, weapons, vehicles, organs, or spacecraft when real sculpted/scanned assets exist.
  3. **Surprising Insight**: Distill the #1 counter-intuitive fact driving the `0–3s` hook, mid-video pivot, and Money-Shot.
- **Zero-Clone DNA (`PRODUCTION_CONTRACT.md`)**: Never reuse camera paths, palettes, sets, or hooks. Lock: (1) **Lighting Mode (A–D) + 4K `.exr` HDRI**, (2) **Hero Money-Shot**, (3) **narrative angle**, (4) **orchestral/sonic palette**.
- **Direct Script Law (`~2.8–3.2 wps`, duration fits script)**:
  - **Word-1 Mechanism Hook (`0–3s`)**: Start straight in the action. **ZERO** meta-intros/fluff (`"How does X work?"`, `"Let's slice it open"`, `"Ever wonder..."`, or filler dummy-hat/crash-test taglines unless genuinely earned).
  - **Step-by-Step Clarity**: Plain words, 8–14 word beats, mid-video pivot, clean payoff/loop.
- **3-Shot Hook (`0–5s`), Continuous World & 9:16 Camera Craft (`cinema_camera.py`)**:
  - **Hook**: `1A (0.0–1.3s)` macro Mute Test (`65–105mm, f/1.8–2.2`) → `1B (1.3–3.2s)` front-3/4 tension/cutaway → `1C (3.2–5.0s)` dive or climax.
  - **Single-Scene Continuous World Law (ZERO Void Teleports)**: Explain the whole mechanism **inside the SAME 3D world** via motion → slow-mo freeze → in-place cutaway/X-ray dive inside the actual object → pull back out to payoff.
  - **3-Speed Cadence (`~1.4–2.0s` ASL)**: `1.0–1.5s` setup → `3.5–5.0s` sustained climax → `1.5–2.0s` payoff; 180° Axis, 6-blade bokeh (`configure_cinema_dof`), `use_motion_blur = True` (`shutter = 0.35–0.50`; `0.55–0.65` fast projectiles/debris), spring recoil shake. `Lens Distortion = 0.0` (`<= 0.002` faces/clinical; `0.004–0.008` wide action only).
  - **9:16 Angles**: 3-Plane Macro (`85–120mm, f/1.4–2.4`, hero `NDC Y = -0.24..+0.60`), 1st-Person 3-Tier (`18–22mm`), `55%`-Occluded OTS (`65–85mm`), Worm's-Eye (`20–24mm`), Rising Crane (`35°→55°`).
- **4 Lighting Modes + Mandatory 4K `.exr` HDRI IBL (`*_env.py` + `cc0_assets.apply_hdri_world`)**:
  - Always light metals, eyes, glass, and terrain with real 32-bit `.exr` HDRIs (`kloofendal_48d_partly_cloudy_puresky`, `kloppenheim_06_puresky`, `studio_small_09`, `hospital_room_2`).
  - **Mode A — Teal Cyclorama**: Matte teal (`linear (0.016, 0.210, 0.286)`) vs warm hero; gate bright skies via `LightPath.Is Camera Ray`.
  - **Mode B — Clinical OR**: `p50 = 0.62–0.72, p05 >= 0.28`, `hospital_room_2.exr` + `6000K` softbox + powder-blue bounce + `8000K` fill + cavity AO.
  - **Mode C — Outdoor / Architectural**: Real 4K `.exr` sky + crisp `0.6°–1.2°` sun shadows vs `2600–3400K` practicals, `128×128` sculpted terrain + true-scale 2K/4K PBR. **ZERO muddy grey `Principled Volume` cloud/haze blobs**; structures/roads MUST conform inside terrain bounds; subsea cameras MUST keep continuous deep subsea world gradients (zero underwater sky-horizon stripes).
  - **Mode D — Nocturnal / Space / Macro**: `2000–2900K` practical pools vs deep cool shadows (`sRGB 6,9,20`) or `#020202` space (`p05 < 2`) + feathered outer-limb Fresnel atmospheric rolloff (zero hard plastic horizon hoops).

---

## 1. Real 3D Assets, Day-1 Cinema Surfaces, Machined Detail & Baked Physics (`src/cc0_assets.py`, `src/studio_physics.py`)
- **Asset Hierarchy (Zero-Key Headless Cached)**:
  1. **Props/Vehicles/Weapons/Rigs**: Blendkit Free API (`load_blendkit_model`/`material`, strips stray `CAMERA`/`LIGHT`), Blender Studio Rigs, Poly Haven (`load_polyhaven_model`), Printables CAD `.stl`, Icosa, Blender 5.3 CC0 Libraries.
  2. **Anatomy/Science/Space/Museum**: NIH HuBMAP HRA (`load_hra_organ`), Z-Anatomy (`load_zanatomy_part`), `molecularnodes`, NASA 3D (`load_nasa_model`), Smithsonian 3D.
  3. **Precision `bmesh` Standard**: NEVER ship low-poly/faceted primitives or destructive `clip_pred` open-mesh face deletions on GLB props. Use smooth **`>= 24×48`** rings/shells, watertight machined wall thickness (`Solidify + Bevel`, `0.5–3mm, segs=2–3`), collars/ribs, hex bolts/rivets, PCBs, and 3D spline cables/vessels (zero floating detached parts, zero `subdiv=1, smooth=False` coal-chunk clods).
  4. **Blocked Domains**: NEVER fetch from `ihdri.com`, `freepbr.com`, `rigmodels.com`, `readyplayer.me`, or `sharetextures.com`.
- **Day-1 Cinema PBR & Weathering (`cc0_assets.build_pbr_material`)**:
  - Load real 2K/4K Albedo/Roughness/NormalGL/AO/Metallic maps (`fetch_polyhaven_pbr`, `fetch_ambientcg_pbr`, `box_projection=True, box_blend=0.25`) — NEVER flat untextured Principled colors on hero props!
  - **Banned Surface Anti-Patterns**: NEVER put `ShaderNodeTexBrick` masonry grids on aircraft/naval hulls; NEVER let `Pointiness` paint uniform pale-white bands on weld rings (always mask with high-contrast noise breakup); NEVER set `visible_glossy=True` or `visible_transmission=True` on large `AREA` lights facing glass, water, or matte anti-fouling hulls (prevents mirror-bar glare).
  - **Weathered Metals, Plastics, Textiles & Liquids**: Metals (`Metallic 0.88–1.0, Rough 0.09–0.36, Aniso 0.45–0.65`); VDI-30 plastic (`IOR 1.49, Noise + Voronoi Smooth F1 -> Bump 0.0005m`); weave/denim/ripstop (`Rough 0.72–0.95, Sheen 0.35–0.55`, real 2K fabric PBR); organs/tissue (`SSS 0.20–0.75, Coat 0.65–0.85, Coat Rough 0.06–0.12`) vs dry bone (`Rough 0.50–0.62, SSS 0.12`); translucent honey/hydraulic fluids (`Transmission 0.90+, Rough 0.02–0.06`, `VolumeAbsorption` for depth — zero milky/peach emission blowout).
- **Baked Real Physics & Multi-Material Shatter (`src/studio_physics.py`)**:
  - Bake Bullet `RigidBody` (`kinematic_until_frame`), `Cloth`, and `shatter_mesh_voronoi` (`bake_all_simulations`). Assign dark weathered casing to outer faces and molten glow **ONLY to sheared bevel rims**.

---

## 2. Photoreal Humans, Pre-Baked MPFB `.blend`, Eyes & Wardrobe (`src/mpfb_characters.py`)
- **Mandatory MPFB Pre-Bake Law (SageMaker Docker Compatibility)**:
  - The SageMaker GPU Docker (`studio-blender53-gpu:latest`) does **NOT** include the `mpfb` addon. ALWAYS pre-bake characters on the dev machine into native **`episodes/<slug>/assets/<actor>.blend`** (NEVER `.glb` — GLB export breaks `.mhclo` garments!) and load via `bpy.data.libraries.load`. `src/sm_turbo_runner.py` packs `episodes/*/assets/*.blend` automatically.
- **Photoreal Eyes & AgX Warm Skin**:
  - `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False`; warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24, InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission (pupil `0.0`); camera-ray Fresnel (`0.34`) cornea; `0.8mm` lower-lid tear meniscus + `0.42m` `AREA` catchlight (`52–62 W`).
  - `warm_grade_mpfb_skin`: `Gamma(1.16) -> HueSaturation(Hue=0.495, Sat=1.16, Val=0.84)` on `Base Color` (`Roughness 0.44, Specular 0.42`), `SSS Weight 0.22–0.35` (`Random Walk (Skin), Radius (1.0, 0.35, 0.20)`), 3D brows, pores/wrinkles.
- **MPFB2 `-Y` Facing, Zero A-Pose & Real Wardrobe**:
  - MPFB2 spawns facing **`-Y`** (`yaw=0° → -Y`, `yaw=180° → +Y`). Eliminate A-pose via `force_rigify_fk_arms()`, clavicle-coupled arms, or CMU `.fbx` mocap; mask/shrink hidden body vertices under garments (`UnderClothes_Shrink -0.011` before `ARMATURE`) so ZERO skin pokes through sleeves/torso; `eb.use_connect = False` in `EDIT` mode.
  - Equip 100% real `.mhclo`/`.glb` garments + smooth continuous beveled goggles/helmets (zero segmented cube frames); crown/helmet `NDC Y <= 0.88`; somatic blinks (`3f/5f`), eye saccades leading head turns (`4–6f`), `jaw <= 14.0°`.

---

## 3. Diegetic Storytelling, `Goyal S Mo` In-World Branding & Pixel-Locked Subtitles
- **ZERO Floating 3D Text Plaques**: Explain mechanics through **Diegetic Visuals Only**: sequential glowing part highlights (`0.8–1.5s`), solid/beveled cutaways, `TexWave` contours & glowing nerve/vascular/current splines, pressure chevrons, and bare calipers/gauges ONLY when a number is essential.
- **Official Channel Branding (`Goyal S Mo` — 100% In-World 3D Only, ZERO 2D Overlay)**: NEVER burn a 2D watermark via `.ass`/ffmpeg. Place **`GOYAL S MO`** physically in-world (casing stencil, barrel engraving, bulkhead plate) — verify it is 100% unclipped inside `|NDC X| <= 0.82` with neutral matte finish.
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920` lock **`Y = 1470–1540 px`** (`NDC Y = -0.560..-0.568`), `56–70 px`, **Natural Sentence Case / Lowercase** (NEVER ALL-CAPS), `DejaVuSans-Bold.ttf`, **`1–4` word single-line chunks** (no dangling prepositions), `#FFFFFF` fill + `3–4 px` `#000000` outline, zero boxes; drop `1.0s` early on silent finales.

---

## 4. Cutaways, AgX Fire/Smoke/Glass VFX & Blender 5.3 Guardrails (`src/studio_compositor.py`)
- **100% Local-Space Shaders**: Bind `TexWave`, turbulence, bump, plasma, and burn masks to `TexCoord(object=local_root).Object` (NEVER World `Geometry.Position`).
- **Cutaways, X-Ray & Stacked Glass**:
  - Prefer real solid CNC cutaways (`Solidify + Bevel`, matching exterior shell color 1:1 — zero pale-mint boxy swaps) and **100% sealed cutaway closure** before exterior impact/detonation beats.
  - **Single-Sided Deck/Hull X-Ray**: Route `Backfacing -> Transparent` so transparent X-ray decks/hulls stay crystal-clear with zero milky fog; constrain X-ray windows strictly inside interior room walls (zero black void trenches).
  - **TIR-Proof Multi-Layer Glass**: NEVER stack pure `Transmission=1.0 + VolumeAbsorption` across multi-ply laminated glass (causes black TIR slabs) — use TIR-proof `Transparent + Fresnel Glass` mixes + `LightPath.Is Shadow Ray -> Transparent BSDF`.
- **AgX-Calibrated Organic Fire, Smoke & Optical VFX (ZERO Toy/Potato Shaders)**:
  - **ZERO `Voronoi(DISTANCE_TO_EDGE)` on Fire/Plasma**; **ZERO 100% opaque hard-edged fireballs or smoke boulders** (no "lava potato" or "grey rock stalagmite" silhouettes!). Always use **multi-shell feathered transparency** (`abs(dot(N,I))^2.1 * domain_warped_noise` into `MixShader(Transparent, Fire/Soot)` + `shadow_bypass`) grounded seamlessly into the blast/crater.
  - **AgX Fire Color Science**: Calibrate emission ramps to **molten amber-gold (`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`)**, keeping core emission **`6–14`** with **`soot_cut ~0.42–0.48`** (prevents cream whiteout or salmon-pink washout).
  - **Shockwaves & Muzzle Plumes**: NEVER build hard-edged cellophane/plastic cone shells! Use thin core-weighted Fresnel grazing rims (`alpha <= 0.10–0.22`) + sculpted Mach-diamond focal nodes + `Emission + Transparent` muzzle flashes.
  - **Shadow Bypass**: Route `LightPath.Is Shadow Ray -> Transparent BSDF` on all glass, shock rings, vapor cones, grates, and X-ray shells.
- **Compositor & Blender 5.3 Traps**:
  - `setup_agx_compositor` using **`scene.compositing_node_group` + `NodeGroupOutput` + `compositor_device = 'CPU'`** (NEVER 4.x `scene.node_tree` / `.glare_type`), linear-light `Fog Glow`.
  - Index `ShaderNodeMix` from `inputs[2],[3]` (FLOAT) / `inputs[6],[7]` (RGBA); append `mesh.materials` BEFORE `bm.to_mesh(mesh)`; use `iter_action_fcurves()`; NEVER slice `mesh.vertices[::n]`; `cycles.transparent_max_bounces >= 18`.

---

## 5. Pure-Python `*_contract.py` SSOT, Handoffs & Ray-Verified Framing QA
- **Single Source of Truth (`src/<slug>_contract.py` + `PRODUCTION_CONTRACT.md`)**: Zero-`bpy` module holding `FPS = 60, TOTAL_FRAMES, AUDIO_VERSION, BEATS, EV`, `QA_HERO_FRAMES`, world coords, and deterministic kinematics shared by 3D, audio, and QA.
- **World-Space Handoffs**: Unparent transferring props/debris into World Space on exact trajectories + `CONSTANT` hide when exited; adaptive keyframes (`step=5`, `1–3f` at impacts).
- **Framing & Ray-Cast QA (`src/verify_framing.py` — `< 0.2s`, 100% PASSED)**: Assert every beat/sub-shot: (1) hero/eyes in `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown `NDC Y <= 0.88`; (2) all **8 bounding corners** inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= 0.72`; (3) 3D camera-to-hero ray-plane clearance + thin-lens macro DoF sharpness.

---

## 6. Day-1 Studio Audio: Real Orchestral BGM (`FluidSynth`), Real CC0 Foley & Voiceover (`audio/`)
- **5-File Modular Split**: `gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py` orchestrated by `generate_audio.py` → `audio/output/master_audio.wav`, `voice_manifest.json`, `subtitles/subtitles.ass`.
- **Real Orchestral BGM (`gen_bgm.py` — ZERO Synthetic Pads)**: Compose multi-track MIDI rendered via **`fluidsynth` + `/usr/share/sounds/sf2/FluidR3_GM.sf2`**, cached as portable `audio/samples/bgm_<slug>.ogg`. Enforce exact **`250–400 ms` digital silence (`peak = 0.00000`)** across `EV["bgm_silence_start"]..EV["bgm_resume"]`.
- **Permanent Real-Foley Law (`src/studio_sfx_engine.py` + `assets/sfx_library/` — ZERO Synthetic `sin/randn` SFX)**:
  - **HARD LAW**: NEVER synthesize primary Foley with `np.sin()` / `np.cos()` / `randn` / `standard_normal()`! ALWAYS use `src/studio_sfx_engine.py` (`place_foley`, `place_layered`, `place_bed`) drawing from the **64 genuine recorded CC0 1.0 studio WAVs** in `assets/sfx_library/` locked **`±1f` (`16 ms`)** to `EV`. Every `gen_sfx.py` MUST pass `studio_sfx_engine.audit_sfx_script()` with **0 violations**.
- **Voiceover (`gen_voice.py`) & Broadcast Mastering (`master_zackd_mix`)**:
  - `en-US-BrianNeural` (`edge-tts`); NEVER hard-slice (`[:max_samples]`) or touch an already-approved voiceover when upgrading SFX/visuals (use `--sfx-only`).
  - Master via `studio_sfx_engine.master_zackd_mix`: **Voiceover-First Broadcast Mix** (`voice_gain=1.15`, `sfx_gain=0.55`, `-7.5 dB` speech-triggered SFX ducking + dynamic `300–3400 Hz` vocal-pocket carve during speech so VO is NEVER buried by explosions/jets/ambience), `-10.5 dB` BGM duck, **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBFS`**, `AAC 320k @ 48 kHz`. Always delete temporary `*_stem.wav` files after mastering.

---

## 7. Cloud GPU Rendering (Modal Fast QA + AWS SageMaker 720p/4K60) & Delivery
- **Hybrid GPU Split & 10× Faster Studio Production Law (USER MANDATE)**:
  - **Multi-GPU Parallel Modal QA (`src/studio_modal.py`, `--shards 4..6`, `16 spp` OptiX)**: Always shard Full-HD (`1080×1920`) QA frames + subtitle burn-ins across parallel Modal GPUs (2–3 frames/GPU = ~20–25s full 17-frame QA, ~15s partial QA2!).
  - **Final 720p30 & 4K60 Renders — AWS SageMaker (`ap-southeast-2`, ECR `studio-blender53-gpu:latest`, bucket `sagemaker-ap-southeast-2-444127970371`, `KeepAlive=0` ALWAYS = `$0` idle)**:
    - **Split-Channel S3**: Static assets stay permanently in `s3://.../bundles/static_assets_v1.tar.gz`; per-run bundles pack **code + audio + `episodes/*/assets/*.blend` only (~300 KB–6 MB, `< 4s` upload)**.
    - **AWS 720p30 6-Shard + `--resume-stitch` (`KeepAlive=0`, ~2–3.5 min)**: `python3 scripts/run_720p_aws_fast.py <slug> <builder> <tag>` — defaults to **6 parallel no-stall shards** (`ml.g6.12xlarge`/`g5.12xlarge` 4-GPU first, 60s auto-failover to `g5/g6.4xlarge`/`8xlarge`/`2xlarge`, `10 spp` GPU-OIDN, slim pack) with automatic S3 **`--resume-stitch`** recovery so a shell timeout NEVER triggers a wasted re-render; stitches `720×1280 CRF 16` + subs → S3 + CloudFront (`HTTP 206`).
    - **Direct Native 4K @ 60fps (`2160×3840`, `scale=200%`, `12 spp`, on-instance `CRF 15 High@L5.2`)**: `python3 src/sm_turbo_4k.py <slug> <builder> <tag> ml.g6.4xlarge 12` (~2–3h/video).
  - **ZERO Local CPU Cycles Renders Law**: NEVER run local CPU Blender Cycles renders! Subagents run ONLY fast pure-Python checks (`compileall`, `wc -l <= 350`, `audit_animation_scene.py`, `verify_framing.py`).
- **Delivery Law (ZERO Git Branch MP4 Bloat)**: NEVER commit MP4s, `*_stem.wav`, or `*.blend1` to Git. Deliver via verified `HTTP 206` CloudFront CDN URL + `UserFacing: true` `.url.json` card (or `gh release`).

---

## 8. Modularity (`<= 350` Lines/File), Parallel Multi-Agent Law & Specialist Roster
- **PERMANENT PARALLEL MULTI-AGENT EXECUTION LAW (USER MANDATE — ZERO SOLO CODING)**:
  - **NEVER write multi-file episode/upgrade code sequentially alone!** ALWAYS act as Orchestrator and launch **5–6 parallel subagents simultaneously** in 1 turn (e.g., Agent 1: Contract + Auto-Framing QA, Agent 2: Env + Materials, Agent 3: Hero Gun/Counter/Props, Agent 4: Stack/VFX/Payoff, Agent 5: Audio + Subtitles, Agent 6: Real Asset Scout/Pack). Target **~2-minute** end-to-end build time!
  - **Fast-Build Toolkit**: Reuse pre-normalized studio prop banks (`assets/*.blend`), shared reusable modules (`src/`), mathematical AABB camera-fit (1st-try framing PASS), and slim episode `assets/` bundles (`< 8 MB`, purge unused legacy files; use `KeepAlive=300` only during rapid look-dev iterations, `0` on final renders).
- **HARD `<= 350` LINES/FILE CAP (ZERO EXCEPTIONS)**: **NO episode file (`src/*.py`, `audio/*.py`, `*.md`) may exceed `350` lines!** Split cleanly (`*_materials.py` + `*_mat_vfx.py`; `hero_body.py` + `hero_vfx.py`).
- **1 Agent = 1 Focused Task & Controlled Waves**: Keep active subagents `<= 20` (prefer waves of 5–12 to avoid LLM quota spikes); kill finished subagents ONLY after reading their result.
- **Specialist Agents (`.agents/agents/`)**: `real-asset-scout`, `gunsmith-anatomy-director`, `motion-physics-director`, `viral-hook-audio-director`, `viral-script-director`, and read-only pixel gate **`zackd-qa-director`**.

---

## 9. Mandatory Per-Pillar `10/10` Scorecard, 5-Gate QA & Roadmap Shipping
- **PERMANENT PER-PILLAR `10 / 10` SCORECARD LAW (USER MANDATE)**:
  - **EVERY** stage & deliverable presented to the user MUST include an explicit **`X / 10` rating** across ALL applicable pillars: **(1) Script**, **(2) Direction**, **(3) Sound (VO + Real Foley + BGM)**, **(4) Camera & Framing**, **(5) Actions & Physics**, **(6) Expressions & Acting** (when characters appear), and **(7) Visual Look-Dev & Lighting**.
  - **ZERO compromises**: Every single pillar MUST reach **`10 / 10`** before locking or rendering. If any pillar is `< 10/10`, explicitly call out the gap and upgrade it to `10/10` first.
  - **Gun Shorts Permanent DNA**: Always open with the **real sculpted 3D gun firing live on Frame 1** (`trigger → hammer → slide recoil + brass eject + fireball`), rotate iconic calibers (never default to 9mm), and mount live zero-parallax measuring gauges on *"How Many X Stop a Bullet?"* episodes.
Pass ALL 5 gates before any final render:
1. `python3 -m compileall -q src audio` + `audit_animation_scene.py` (`0 FAIL`, all files `<= 350` lines).
2. `verify_framing.py` (`100% PASSED`) — zero local CPU Cycles renders.
3. Live `0.25s` `ffmpeg` subtitle burn-in dry-run (`subtitles.ass` + `subtitles/fonts/` + `master_audio.wav`).
4. Audio & sync audit: `audit_sfx_script()` (`passed=True`, `0` synth violations), `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, exact `0.00000` climax BGM mute, **voiceover clearly `+6 dB` above SFX during speech**, waveform-locked 1–4 word subs.
5. **Strict `10 / 10` Pure `@zackdfilms` QA Director Loop (`zackd-qa-director`) — 10× Faster Parallel QA Law**:
   - **Multi-GPU Parallel Modal QA (`--shards 4..6`, `16 spp` OptiX)**: Shard Full-HD (`1080×1920`) QA frames + subtitle burn-ins across parallel Modal GPUs (2–3 frames/GPU = ~20–25s full 17-frame QA, ~15s partial QA2!).
   - **10× Faster Parallel QA Vision Swarm (MANDATORY)**: NEVER inspect QA frames sequentially in the orchestrator! Immediately spawn **parallel QA Vision subagents** (1–2 frames/agent in 1 turn) via `view_file` so ALL QA frames are pixel-audited simultaneously in ~5–8s, returning structured `FRAME | SCORE/10 | P0/P1/P2 | FILE+LINE FIX`.
   - Issue **`VERDICT: APPROVED` ONLY at `SCORE: 10/10` with ZERO P0, ZERO P1, ZERO P2** across every pillar (Script, Direction, Sound, Camera, Actions, Expressions, Look-Dev). Never render final `720p30`/`4K60` below `10/10`.
   - On `REJECTED`: keep already-locked (`10/10`) frames untouched, dispatch surgical Fix Engineer for failing frames only, re-QA only failing frames via sharded Modal QA + Vision Swarm, and loop until **`10/10`**.
- **Continuous Auto-Improvement, CloudFront Delivery & Fast Pre-QA Anti-P0 Law (USER MANDATE)**:
  - **Permanent Direct-Play CDN**: Deliver ALL AWS S3 MP4s via CloudFront India Edge (`https://d3o5oj0m014z9c.cloudfront.net/<slug>/<file>.mp4`, Dist `EIW3WIOCAI1UN`, `HTTP 206, inline, video/mp4`) — `sm_turbo_runner.py` sets inline metadata automatically.
  - **0ms Gunfire & Bullet-Cam DNA**: Keep `0.00..0.48s` (and secondary blasts) speech-free with `0ms`-attack recorded WAVs (`gunshot_*_0ms.wav`) via dual-gain `master_zackd_mix`; lock Bullet-Cam `d(cam - bullet)/df == 0` against clean teal/sky cyclorama with `LayerWeight(Facing)^3.8` Mach cone (`0.0` veil over bullet) and `3` nested teardrop `|N·I|^2.2 * noise` amber-gold muzzle plumes (zero jagged stars).
  - **Pre-QA Anti-P0 & Speed Gate**: After every QA round, codify new P0 root causes permanently. Always check BEFORE GPU boot: (1) no `visible_glossy=False` 200W+ diffuse floodlight trap washing out black polymer (`lin 0.010..0.015`) or HDRI washing flat metal lead (`lin 0.007..0.045`); (2) raycast upper sky corners & bench bottom edge (zero sky blockers / bare legs); (3) frustum-scan debris/sparks (`visible_sparks=0` after muzzle beat); (4) `>= 1.5mm` 3D bullet-plug clearance & smooth `>= 64`-seg macro rims; (5) 1-sec `--python-expr` shader checks, `QA_SAMPLES=16` OptiX, Modal `--shards 4..6` + Vision Swarm (or 2-ep batched `ml.g6.8xlarge`), and failing-frames-only re-renders.
- **Pre-Push & Continuity**: Clean `*_stem.wav` & `__pycache__`, keep `AGENTS.md < 23.5 KB`, update [`PROGRESS_AND_HANDOFF.md`](PROGRESS_AND_HANDOFF.md) + [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md).
