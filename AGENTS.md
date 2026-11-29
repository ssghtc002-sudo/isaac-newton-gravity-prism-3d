# AGENTS.md — 3D Science & Action Short Production Playbook (V14 Master Cinema & Creative Uniqueness Standard)

Mandatory engineering & creative standards verified across **Episode #1–#16 (`fighter-jet-ejection`, `falling-elevator`, `helicopter-autorotation`)**, a **10-Short `@zackdfilms` empirical breakdown**, and a **9-frame forensic micro-detailing study (*"The Stray Bullet That Changed Direction"*, 564K likes)**. Every agent working on concept, script, voiceover, modeling, character acting, shaders, lighting, destruction FX, camera, 3D graphics, Foley SFX, BGM, subtitles, or Modal 4K rendering MUST follow V14 from Frame 1.

---

## 0. Research-First Mandate, Creative Uniqueness DNA & Viral Cinema Blueprint (Mandatory on Every Episode)
- **Deep Topic Research First (ZERO Code/Script/3D Before Research)**:
  - Before writing a single line of script, Blender code, or audio, ALWAYS run thorough **topic & reference research** (web search / engineering specs / historical records):
    1. **Verified Science, Engineering & Facts**: Confirm exact real-world physics, numbers, failure sequences, and historical/mechanical accuracy — zero guessed mechanisms or myths.
    2. **Authentic Visual & Anatomy Blueprint**: Research real-world hero dimensions, sub-parts, materials, paint schemes, control layouts, and role-accurate uniforms/environments so nothing looks generic or invented.
    3. **Surprising Insight Extraction**: Distill the single most counter-intuitive real fact or hidden mechanism from research to drive the `0–3s` hook, `12s` re-hook, and Signature Money-Shot.
- **Zero-Clone Creative Identity (Every Video Must Be Unmistakably Unique)**:
  - NEVER copy-paste camera paths, color palettes, environment layouts, music grooves, or hook phrasing from a previous episode.
  - Lock a bespoke **Episode Creative DNA** before writing code: (1) distinct **lighting/color signature** (e.g., golden-hour amber/teal, surgical white/crimson, subterranean tungsten/cobalt, sunlit ochre/cyan), (2) one unforgettable topic-specific **Hero Signature Money-Shot** (e.g., bullet-ride through shattering concrete, seamless exterior-to-cockpit-to-X-ray fly-through, sub-millisecond mechanism macro), (3) tailored **narrative angle** (survival hack, historical twist, hidden physics illusion, split-second malfunction), and (4) unique **sonic palette/instrumentation**.
- **Script & Retention Architecture (`85–125 words` / `30s`, `~2.8–3.3 words/sec`)**:
  - **In-Medias-Res Hook (`0–3s`)**: Start straight in the action or concrete premise (`"He shot the pistol..."`, `"If you drop..."`). Zero greetings or intros.
  - **Show, Don't Tell + 12s Mid-Video Re-Hook**: Narration reveals the *hidden physics/twist* while visuals deliver the shock; drop a fresh curiosity pivot around `10–15s` (`"But that's not the deadly part..."`) using tight 8–12 word beats (`"But..."`, `"Instead..."`, `"So..."`). Match POV to **2nd-person `"you"`** (explainers/survival) or **3rd-person past** (true events).
  - **Seamless Loop Ending (`28–30s → 0s`)**: Phrase the final beat so its rhythm and grammar flow directly back into Sentence 1, driving 1.3x–1.8x natural rewatches.
- **Cinema Camera, Motion Blur & Editing Rhythm (`cinema_camera.py`)**:
  - **1.8–3.0s Pattern Interrupts**: Never hold static framing `>3s`. Aggressively alternate focal lengths (`24mm` wide stakes → `85mm` macro surface detail → `35mm` over-the-shoulder), foreground whip-past parallax, fast match cuts, and cm-scale tracking at creamy shallow DOF (`f/1.8–f/2.8`; widen to `f/7.1+` ONLY when floating 3D diagram labels are onscreen).
  - **Real Motion Blur, Speed-Ramping & Damped Shake**: Enable Cycles `use_motion_blur = True` (`shutter = 0.35–0.50`); ramp time to `0.08x` slow-mo at exact fracture/ricochet milliseconds then snap back to `1.0x`; drive impact lens shake with **spring-damped decay impulses** (never random jitter); preserve strict **180° Action Axis** direction across cuts.
- **Lighting Contrast, Contact Realism & Backdrops (`*_env.py`)**:
  - **Warm/Cool Contrast Ratio**: Ban flat uniform lighting — pair a warm key (`3800–4500K`) with a crisp cool cyan/sky rim (`7500–9000K`) and subtle atmospheric depth haze (`Volume Scatter` clamped low for clean OIDN).
  - **Grounded Contact Shadows**: Every boot, tire, sandbag, prop, and hand must cast crisp grounded AO/contact shadows (zero floating/pasted look).
  - **Three Backdrop Modes**: (a) **Grounded Real-World Outdoor/Indoor Set** with layered architectural/terrain depth (preferred for action & real events), (b) Clean **Blue/Cyan Studio Blueprint + Grid Floor** for pure inventions/mechanics, or (c) **Dark Moody Architectural Interior** with practicals + cyan rim light.
- **Minimal Visual Cues & Lower-Third Captions (`subtitles/subtitles.ass`)**:
  - Prefer delicate translucent cyan **toroidal vortex/shock rings**, glowing Fresnel cutaways, and a **single minimal 3D arrow** over bulky tubes or plaques; keep pure cinematic action frames **plaque-free**.
  - Burned-in **1–4 word chunks** synced to voice cadence, bold white sans-serif with crisp black stroke (no boxes), centered `NDC Y ≈ -0.45..-0.58` above Shorts chrome, with selective amber/crimson highlights on high-stakes words.

---

## 1. Photoreal Hero Asset Craft, Micro-Detailing & Physical Impact Destruction (Anti-Toy Standard)
Never ship smooth primitive "toy/cartoon" meshes, flat plastic shaders, or intact walls during impacts:
- **Multi-Part Hard-Surface Hero Sub-Assemblies (Zero Primitive Boxes/Cylinders)**:
  - Build every hero prop (firearms, aircraft, vehicles, projectiles, mechanisms) as a **layered multi-component assembly** with recessed cutouts, functional fasteners, and crisp edge bevels (`bmesh.ops.bevel`, `width 0.0008–0.003m`, `segments=2–3`) catching sharp sky/key specular highlights.
  - Model recognizable micro-parts: angled cocking serrations, stepped sights, recessed ejection ports exposing internal barrel hoods, curved trigger guards, exposed hammers/safeties, checkered grips with recessed brass screws, rivets/latches, micro-stenciled markings, and **animated secondary parts** (cycling slides, spinning rifled projectiles, ejecting hollow brass casings).
  - For bullets/projectiles & macro parts: sculpt real **recessed/stepped base rims**, crimp rings, and ogive curvature — never a featureless cylinder.
- **3-Layer Anti-Plastic Procedural PBR Shading (Mandatory on Every Hero & Set Surface)**:
  - NEVER assign flat uniform `Base Color` + scalar `Roughness`. Combine all **3 procedural layers**:
    1. **Macro Color & Grime Breakup**: `ShaderNodeTexNoise` + `ColorRamp` (oil smudges, soot, sun fade, edge wear).
    2. **Spatially Varying Roughness**: Multi-scale `Noise`/`Voronoi` -> `MapRange` (blued steel `0.16–0.34`, `Metallic 0.90`, `Coat 0.18`; hammered copper/brass `0.14–0.48`, `Metallic 0.94`; matte aircraft/painted metal `0.24–0.52`; concrete `0.68–0.92`).
    3. **Micro-Surface Bump/Normal Relief**: Fine `ShaderNodeBump` (`Strength 0.04–0.22`) for longitudinal metal milling, rifling striations & copper scratches, wood grain, concrete aggregate pores, burlap weave, or dirt grit.
- **Progressive Physical Damage & Real Surface Penetration (Never Pass Through Intact Planes)**:
  - **Progressive Hero Deformation**: Projectiles/colliding parts visibly **deform, mushroom, flatten, and pick up metallic scuffs/soot** across successive impact beats.
  - **Metal Sheet Penetration**: Generate a real **outward-bent jagged petaled exit hole** around punctures on seamed/corrugated metal walls.
  - **Drywall / Plaster Impact**: Trigger a directional **soft volumetric dust burst + fine gypsum particle cloud** billowing from a dark scorched entry crater with directional shadows.
  - **Concrete / Masonry Shattering**: Explode barriers into **25–40 varied irregular beveled angular rigid-body chunks** radiating around the projectile under shallow DOF.
- **Grounded Real-World Environments & Layered Depth**:
  - **Outdoor Sets**: Displaced bumpy dirt/sand ground with sparse dry grass tufts, sculpted stacked burlap sandbags, cinderblocks, steel H-beams + stenciled timber baffles, textured berms, and distant silhouettes (water towers, skyline, haze) against a clean sky gradient.
  - **Indoor Sets**: Recessed ceiling fluorescent light strips, HVAC ceiling vents, acoustic/structural wall panels, and an out-of-focus background human/subject establishing spatial stakes and parallax.
- **Delicate Ballistic Cues & Anatomical Hand Grips**:
  - Use thin translucent cyan **toroidal vortex rings** trailing fast objects and a **single minimal glowing cyan arrow** for force/recoil cues.
  - Pose realistic curled fingers, thumbs-forward firing/control grips, knuckles/nails, and natural skin SSS (`Subsurface Weight 0.12–0.18`) with strict zero-clipping prop contact.

---

## 2. Photoreal Eyes, Micro-Acting, Emotion & Character Realism (`src/mpfb_characters.py`)
Never ship dark/black eyes, robotic linear motion, gaping jaws, or generic outfits:
- **Disable Eye & Eyelash Shadow Blocking**: Set `eye_obj.visible_shadow = False` and `lash_obj.visible_shadow = False` (`caustics_refractive = False` otherwise causes TIR blackout on iris/sclera).
- **Per-Actor Independent `EnhancedEye` + Front-Facing Cornea**:
  - Always `node.node_tree = node.node_tree.copy()` per actor; warm ivory sclera `(0.95, 0.92, 0.89)`; `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission gated by `InnerOuterLayerColorSwitch` (pupil stays `0.0` black).
  - Replace refractive outer cornea with Camera-ray front-facing `LayerWeight(Fresnel, Blend=0.34)` mixing `Transparent BSDF` + `Glossy BSDF(Roughness=0.014)` (`Backfacing`/non-camera -> `Transparent BSDF`).
  - Use a `0.42m` softbox `AREA` eye catchlight (`52 W` day / `62 W` night, `diffuse_factor = 0.11–0.28`, `specular_factor = 1.75–1.80`) aimed at `Z ≈ 1.62m` via quaternion tracking (never tiny `POINT` lights erased by OIDN).
- **Natural Micro-Acting, Weight & Facial Emotion Arc**:
  - **Living Presence**: Add subtle chest breathing, asymmetric blinks (`3f close / 5f open` every `2.5–4s`), and **eye darts (saccades) leading head turns by `4–6 frames`**.
  - **Anticipation, Recoil & Micro-Expressions**: Never linear/robotic curves — propagate recoil/impacts along a kinetic chain (`hand → shoulder → torso → head`), animate eyebrow furrow (`corrugator`), flinch/squint on shock, and subtle hair/cloth follow-through.
  - **Eyelids & Jaw Limits**: Keep `-5.0°` relaxed upper-eyelid open baseline (`orbicularis03`); clamp `jaw <= 14.0°` (speech `8.5°–9.5°`, shock peak `10.5°`) with smile attenuation (`jaw_calm`).
- **Role-Authentic Costumes & Clean Arm Shrink**:
  - Dress characters in **topic-authentic uniforms & weathered gear** (e.g., tactical olive flight suit + helmet/visor/gloves for pilots, range ear-pro, surgical scrubs) — never generic templates; for civilians use clean closed-neck garments (`mindfront_lusekofta.mhclo` + `mindfront_male_trousers_2.mhclo` + `toigo_ankle_boots_male.mhclo`, never plunging `elvs_male_boho_top1.mhclo`).
  - Include `upperarm`/`lowerarm` (stop before `wrist`/`hand`/`neck`) in `UnderClothes_Shrink` (`-0.011` before `ARMATURE`); unlock `use_connect = False` strictly in `EDIT` mode (`edit_bones`).

---

## 3. Crisp 3D Engineering Labels, Formulas & Typography (`src/build_*_scene.py`)
- **Action-First Plaque Discipline**: Reserve floating 3D callout plaques strictly for dedicated engineering cutaway/diagram/telemetry beats — keep pure cinematic action shots **100% plaque-free**. Never add redundant Beat 6 sky titles unless requested.
- **High-Contrast Obsidian Backing & 2-Zone Metallic Text**:
  - When a 3D label IS used in daylight, mount it on a chamfered dark obsidian plaque (`Base Color (0.008, 0.012, 0.020)`, `Roughness 0.45`, specular `0.10`, `visible_shadow = False`) with glowing cyan/gold trim + dark-rimmed pointers (`>15:1` contrast).
  - Shade text via Object-Space `|N.z| > 0.85` (crisp face vs dark obsidian-bronze extrusion, AgX-safe emission `1.35–2.10`, NEVER `5.0+`).
  - Keep `char_h_ndc >= 0.032–0.042`, ultra-subtle bevel (`<= 0.00025m`), extrusion `0.0018–0.0030m`, tracking `space_character = 1.08–1.12`, omit thick `Keyline` (`offset <= 0.015`), and use bundled `DejaVuSans-Bold.ttf` with verified real math glyphs (`·`, `₁`, `₂`, `²`, `−`, `×`, `→`, `ε`, `Φ`, `ρ`).
- **Exact DOF Plane & Sightlines**: Place labels strictly on `focus_dist ± 0.15m` with `fstop >= 7.1`, clear of hands/subtitles (`NDC Y >= -0.45`), omit center glass mullions (`X=0`), and offset `PointerSleeve` halo perpendicular to pointer ray (`normalize(v_fwd - seg_dir * dot(v_fwd, seg_dir))`).

---

## 4. Volumetric Optics, X-Ray Cutaways, Fireballs & Local-Space Shaders (`src/build_*_scene.py`)
- **100% Local-Space Shaders**: Drive `ScanZ`, `BurnZ`, procedural bump, and plasma off `ShaderNodeTexCoord.Object` bound to the prop's local root Empty (NEVER World `Geometry.Position`).
- **Organic 3D Fireballs & Open-Ended Additive Beams**:
  - Displace icosphere fireballs with 3D turbulence and shade via `(1 - Facing)^p * 3D Noise` (never flat concentric rings).
  - Pass `end_fill_type="NOTHING"` (`cap_ends=False`) on beam/cone meshes; shade with `ShaderNodeAddShader(Emission, Transparent)` gated by `Camera Ray * (1 - Backfacing)`.
- **Shadow Bypass, Hollow Fresnel X-Ray & Blender 5.3 Traps**:
  - Route `LightPath.Is Shadow Ray -> Transparent BSDF` on every glass (`Transmission > 0.5`) or X-ray shell.
  - For internal skeleton X-rays, fade clothes/hair/eyes/teeth 100% transparent and shade ONLY `Body` with `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.8))`. Cap flat enclosed glass glow `<= 0.24` (`front_glass <= 0.14` rim-only); disable cabin X-ray (`0.0`) on showcase finales; build sparks as 3D tapered tubes + ember spheres.
  - **Blender 5.3 `ShaderNodeMix` Trap**: Always index typed sockets from `node.inputs[2:]` (`inputs[2], inputs[3]` for `FLOAT`; `inputs[6], inputs[7]` for `RGBA`) — NEVER `[s for s in node.inputs if s.type == "VALUE"]` (catches `Factor` at `inputs[0]`). Append materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`); set `cycles.transparent_max_bounces >= 16`.

---

## 5. Zero-Clipping Hand/Prop Choreography, World-Space Handoffs & Framing QA (`src/verify_framing.py`)
- **World-Space Multi-Phase Handoffs**: Unparent transferring props (pins, thrown weapons, casings) into World Space driven by exact evaluated bone/vertex trajectories (`0.000mm` handoff error); hide exited debris via `CONSTANT` visibility keyframes so it never reappears.
- **Clearance, Bounds & Framing**: Audit finger/cuff clearance at peak frames; sample IK/FK at `step=5` + dense `1–3f` impact windows (`~450–550` keyframes, build `< 75s`); assert evaluated enclosure bounds (`|x|`, `|y|`, `max_z`); maintain `src/verify_framing.py` checking all 6 beats in 9:16 NDC clear of subtitles (`NDC Y < -0.55`) with **100% PASSED**.

---

## 6. Broadcast Voiceover, 3-Layer Hollywood Foley SFX & Dynamic BGM Arc (`audio/generate_audio.py`)
- **Expressive Neural Voiceover (`edge-tts` — Never Rushed Local Int8)**:
  - Use studio neural voices (`en-US-BrianNeural`, period-appropriate accents); NEVER hard-slice (`[:max_samples]`) speech — use natural comma phrasing + gentle adaptive `atempo <= 1.12x` + generous `timeline.json` windows.
  - **Prosody & Micro-Pause Sculpture**: Insert **`120–220ms` dramatic silence** just before twist/payoff words; subtly vary pace/weight (`+4%` urgency on escalation, `-5%` grounded weight on reveal); apply broadcast vocal polish (`+2 dB @ 120 Hz` warmth, `+2.5 dB @ 3.2 kHz` presence, clean de-ess).
- **Mandatory 3-Layer Hollywood Foley SFX Stack**:
  - Layer every major physical action (gunshot, latch snap, fracture, crash, shatter) with **3 distinct frequency bands**: (1) **Sub-bass punch (`40–80 Hz`)**, (2) **Mid physical body/crunch (`200 Hz–2 kHz`)**, and (3) **High metallic/glass/spark transient (`4–12 kHz`)**.
  - Sync impacts within **`±1 frame` (`16 ms`)**, add subtle air-whooshes on camera whip-pans/cuts, stereo-pan flying debris/ricochets with pitch randomization, and run a subtle continuous **Room Tone / Ambience Bed** (wind, cabin hum, distant city) so pauses never sound dead.
- **3-Act Dynamic BGM Arc & Climax Silence Drop**:
  - Score a custom emotional arc per episode: Beat 1–2 minimalist pulse/sub-drone (curiosity) → Beat 3–5 rising percussive/string tension → **Climax `250–400 ms` total BGM mute (stinger drop)** right at the peak shock/impact so Foley SFX hits 10x harder → Beat 6 clean resolution swell.
  - **Broadcast Master Spec**: `48000 Hz` stereo, BGM vocal-pocket EQ cut (`250–3500 Hz`), `-9.5 dB` sidechain ducking under voice, **`-14.0 LUFS`** integrated loudness, true peak **`<= -1.5 dBFS`**, final MP4 audio **`AAC 320 kbps` @ `48 kHz`**, verified against `voice_manifest.json` and `subtitles.ass`.

---

## 7. Default `60 fps` YouTube Shorts → True 4K Unified Modal Cloud Pipeline (`episodes/<name>/`, `.github/workflows/render-episode-4k.yml`)
- **Default = `60 fps` (`1800` frames / `30.0s`)**: Always default new Shorts to `60 fps` for silky motion and YouTube's highest 4K 60fps bitrate tier.
- **Unified Episodes Architecture**: Place every new short in `ssghtc002-sudo/isaac-newton-gravity-prism-3d/episodes/<episode-name>/` and render via `.github/workflows/render-episode-4k.yml` (`-f episode=<name> -f workers=10 -f samples=16 -f upscale_4k=true`), reusing repo Modal secrets and publishing to GitHub Release `<episode-name>-4k` (`<safe_name>_4k.mp4`).
- **10-GPU Parallel Render (`Blender 5.3.0`, Cycles OPTIX + GPU OIDN)**:
  - Render native `1080×1920` (`scale=100%`, `60 fps`; use `iter_action_fcurves()` for Blender 5.x Slotted Actions), then upscale to **True 4K (`2160×3840`, `60 fps`)** Lanczos ARRI-Alexa MP4 (`libx264`, `High@L5.2`, `CRF 15`, `yuv420p`, `AAC 320k @ 48 kHz`, `-movflags +faststart`).
- **Mandatory `--draft-preview` Mode (`~$0.25–$0.35`)**:
  - Support `--frame-step` (default `1`) in `build_*_scene.py` and `--draft-preview` in `render_on_modal.py`: renders `scale=67` (`724×1286`), `samples=8`, `--frame-step 2` (`30 fps`, `900` frames) across 10 GPUs -> `<safe_name>_draft_720p.mp4` (`<episode-name>-draft`). Never render all 1800 frames twice at 720p and 4K.
- **ARRI-Alexa Bloom & Warm Cache**:
  - `scale=2160:3840:flags=lanczos` (NEVER `:accurate_rnd=1`); bloom `eq=brightness=-0.52:contrast=2.8,gblur=sigma=22` + `screen:all_opacity=0.20` (1080p: `sigma=12`, `opacity=0.22`).
  - Keep `render_on_modal.py`'s `modal.Image` setup layers byte-for-byte identical to cached `studio_image` (`/opt/newton_repo`) so Modal boots warm and pulls code via `git fetch --depth 1 origin main && git reset --hard origin/main`. Always dry-run the exact `ffmpeg -filter_complex` locally on a `0.2s` clip before pushing.

---

## 8. Strict `1 Agent = 1 Single Focused Task` Crew Rule
- **NEVER assign 2–3 combined roles to one subagent.** Split productions into dedicated single-responsibility agents on non-overlapping files (`Lead Director`, `Camera & Framing`, `Hero Prop / X-Ray`, `Character Animator`, `Environment`, `3D Labels`, `Scriptwriter`, `Voice / TTS`, `Foley SFX`, `BGM Composer`, `Finale Cleanup`) with explicit mathematical handoff contracts (world coords, sockets, frame milestones).

---

## 9. Mandatory Modal 720p+ HD Visual QA, Frame-1 Mute Test & Anti-Toy Gate
Never push blind to Modal 4K — pass ALL checks first:
1. `python -m compileall -q src` + AST undefined-name check on all Python files.
2. `python src/verify_framing.py` (**100% PASSED**) + `python src/labels_3d.py` (**0 errors**).
3. Live `ffmpeg` 0.2s 4K filter-graph validation with bundled `subtitles/subtitles.ass`, `subtitles/fonts/`, and `-c:a aac -b:a 320k -ar 48000`.
4. Audio audit: `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, 3-layer SFX punch, climax BGM silence drop, room tone bed, zero word truncation.
5. **720p+ HD Full-Quality Cycles Visual Inspection on Modal (`Blender 5.3.0`, `scale >= 67%` → `>= 724×1286`, `samples >= 16`, OPTIX + GPU OIDN)**:
   - Render all 6 beat frames **PLUS a dense consecutive sequence of Beat 1's hook** and visually inspect **EVERY frame with `read_file`**.
   - **V14 Master Cinema QA Checklist**:
     - **Frame-1 Mute Test**: `0.0s` frame clearly sells hero silhouette, conflict, and visual curiosity in `<0.5s` with sound off.
     - **Unique Creative DNA**: Distinct color palette, lighting contrast (warm key + cool rim), bespoke signature shot, and authentic character costumes (zero recycled templates).
     - **Anti-Toy Detailing**: Multi-part beveled hero geometry, 3-layer roughness/grime/micro-bump variation (zero flat plastic), real physical destruction on impacts (deformed projectiles, curled metal exit holes, dust bursts, 25–40 angular masonry shards), crisp grounded contact shadows, and creamy macro DOF (`f/1.8–f/2.8`) without plaque clutter.
     - Fix every visual/acting/text flaw and re-verify at `720p` full quality before triggering `--draft-preview` or the 10-GPU 4K render.

---

## 10. Viral Shorts Roadmap Memory (`VIRAL_SHORTS_ROADMAP.md`)
- Next 30 approved episode topics live in [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md). On "next video" / "next topic", pick the first `TODO` row, mark `🟡 IN PROGRESS` at start and `✅ 4K (<tag>)` on delivery in the same commit.

---

## 11. Pre-Push & Release Shipping Checklist
- Delete intermediate audio stems (`voice_stem.wav`, `bgm_stem.wav`, `sfx_stem.wav`) keeping `master_audio.wav` + `voice_manifest.json`; delete `src/__pycache__`; add concise episode `README.md` (6-beat table + 4K 60fps / 320k specs).
- Trigger `.github/workflows/render-episode-4k.yml` (`workers=10`, `samples=16`, `upscale_4k=true`), verify `ffprobe` (`2160x3840`, `60/1`, `1800` frames, `30.0s`) and Release `<safe_name>_4k.mp4`, then mark roadmap `✅ 4K`.

