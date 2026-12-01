# AGENTS.md — 3D Science & Action Short Production Playbook (V15 `@zackdfilms` 10-Short Forensic Master Cinema Standard)

Mandatory engineering & creative standards empirically reverse-engineered from **10 diverse `@zackdfilms` viral Shorts (`~68M` combined views; 30 native `1080×1920` HD frames + full chronological storyboards)** across Medical/OR, Hard-Surface Macro, Micro-to-Macro Biology, Everyday Appliances, Vehicle POV Action, Architectural Crowds/Fire, Ballistics, Extreme Insect Macro, Historical Spy Gadgets, and Character Drama — combined with verified lessons from **Episodes #1–#17**. Every agent working on concept, script, voiceover, modeling, character acting, shaders, lighting, cutaways, destruction FX, camera, 3D graphics, Foley SFX, BGM, subtitles, or Modal 4K rendering MUST follow V15 from Frame 1.

---

## 0. Research-First Mandate, Creative Uniqueness DNA, Variable Pacing & Camera Grammar
- **Deep Topic Research First (ZERO Code/Script/3D Before Research)**:
  - Before writing a single line of script, Blender code, or audio, ALWAYS run thorough **topic & reference research**:
    1. **Verified Science, Engineering & Facts**: Confirm exact real-world physics, dimensions, failure chains, and historical accuracy — zero guessed mechanisms or myths.
    2. **Authentic Visual & Anatomy Blueprint**: Research real hero sub-parts, materials, model markings/engravings, control layouts, and role-accurate uniforms/environments so nothing looks generic or invented.
    3. **Surprising Insight Extraction**: Distill the single most counter-intuitive fact to drive the `0–3s` hook, `12s` re-hook, and Signature Money-Shot.
- **Zero-Clone Creative Identity (Every Video Must Be Unmistakably Unique)**:
  - NEVER copy-paste camera paths, color palettes, set layouts, music grooves, or hook phrasing from a previous episode.
  - Lock a bespoke **Episode Creative DNA** before writing code: (1) distinct **lighting/backdrop mode** (from the 4 verified modes below), (2) one unforgettable topic-specific **Hero Signature Money-Shot** (e.g., velocity-matched bullet-ride, backlit arterial-finger cutaway, surface-conforming wave contour, miniature-curved Earth diorama, localized cloth peephole reveal), (3) tailored **narrative angle** (survival hack, historical tragedy, hidden physics twist, micro-scale marvel), and (4) unique **sonic palette**.
- **Script & Retention Architecture (`85–125 words` / `30s`, `~2.8–3.3 words/sec`)**:
  - **In-Medias-Res Hook (`0–3s`)**: Start straight in the visual shock or concrete premise (`"He shot the pistol..."`, `"A piece of your skull..."`). Zero greetings or intros.
  - **Show, Don't Tell + 12s Re-Hook**: Visuals deliver the shock while narration reveals the hidden physics; drop a curiosity pivot at `10–15s` (`"Now what if you..."`, `"But the real reason..."`) in tight 8–12 word beats. Match POV to **2nd-person `"you"`** (explainers/survival) or **3rd-person past** (true events).
  - **Seamless Loop Ending (`28–30s → 0s`)**: Phrase the closing beat to flow grammatically straight back into Sentence 1.
- **3-Speed Variable Cut Cadence, Macro Resets & Motivated Transitions (`cinema_camera.py`)**:
  - **Variable Cadence (`~1.4–2.0s` ASL)**: Ditch uniform `2.5s` beats — use rapid **`1.0–1.5s` macro/setup cuts** → one **`3.5–5.0s` sustained hypnotic climax** (slow ECU push-in, evolving cavity master, or rising crane) → **`1.5–2.0s` payoff**.
  - **Macro Environment/Kelvin Resets (`Every 5–6s`)**: Shift lighting temperature or location every `5–6s` (e.g., teal studio → warm tungsten interior → neutral fluorescent → sterile finale) or use **Macro ↔ Human Scale Ping-Pong** (`0.03mm` subject ↔ operator/museum witness) as visual retention resets.
  - **Motivated Transitions Over Jarring Cuts**: Bridge massive time/scale jumps (`>10⁶×`) with **circular optical iris/aperture tunnels**, **vertical momentum wipes**, **foreground wall-corner spatial wipes**, **mirror-angle architectural match-cuts**, or **diegetic monitor push-in + edge whip-pan**.
- **9:16 Vertical Cinema Framing Grammar & Motion Blur**:
  - **Embodied 1st-Person 3-Tier Vertical Stack (`18–22mm`)**: Stack gauges/horizon (top) + gripping hands/controls (mid) + pedals/feet (bottom) inside 9:16; add `20°–45°` Dutch rolls on G-forces.
  - **3-Plane Macro Optical Depth Sandwich (`85–120mm`, `f/1.4–f/2.4`)**: Place a blurred foreground anchor (hex nut, fingertip, vortex ring) `5–12cm` in front of lens → tack-sharp hero focus centered at `NDC Y ≈ 0.0` (hero zone `NDC Y = -0.24..+0.60`) → clean complementary backdrop; drive `35°–50°` diagonal leading lines.
  - **Signature Specialty Angles**: **55%-Occluded OTS Voyeur Macro** (`65–85mm, f/2.0`), **Floor-Skimming Worm's-Eye Deep-Focus Two-Shot** (`20–24mm, Z≈0.14m, f/6.3–8.0`), **Low Bumper Telephoto Compression** (`100–135mm, f/2.8–4.0`), **Rising High-Angle Crane** (`35°→55°`), and **Miniature-Curved Horizon Diorama** (`24–28mm` mounting giant landmarks directly onto curved Earth + `1.018×` Fresnel atmosphere).
  - **Real Motion Blur, Speed-Ramping & Optical Compositor**: Enable Cycles `use_motion_blur = True` (`shutter = 0.35–0.50` standard; boost to **`0.55–0.65`** for velocity-matched projectile rides, time-lapse limb speed, and radial wheel-spin blur). Ramp slow-mo to `0.08x` on impact milliseconds; use **spring-damped decay impulses** for shake; preserve strict **180° Action Axis**.
  - **Compositor Chromatic Aberration Discipline**: Clamp `Lens Distortion` dispersion **`<= 0.002` (or `0.0`)** on close-up portraits, eyes, and clinical medical shots (prevents yellow-green sclera fringing); reserve subtle **`0.004–0.008`** radial dispersion + high-threshold `Glare(FOG_GLOW)` strictly for wide-action/nocturnal/vehicle shots.
- **4 Verified `@zackdfilms` Lighting & Backdrop Modes (`*_env.py`)**:
  - **Mode A — Complementary Cyan/Teal Studio Cyclorama**: Solid matte teal wall (`#227e92`, linear `(0.016, 0.210, 0.286)`) or radial-lit cyan sweep (`#479fb5 → #a7ccc4` / `#70b5c9`) paired with warm hero tones (skin, sienna, orange, gold, walnut). For outdoor vivid cyan skies (`#37edfd`), override `LightPath.Is Camera Ray` on the World shader while keeping color-accurate neutral/warm daylight IBL on subjects.
  - **Mode B — High-Key Clinical OR / Bright Medical Studio**: Zero crushed blacks — target **`p50 = 0.62–0.72`**, shadow floor **`p05 >= 0.28`**. Huge overhead `1.5–2.0m` `6000K` softbox + powder-blue OR backdrop (`linear (0.24, 0.50, 0.78)`) + `8000K` cool fill + tight cavity AO.
  - **Mode C — Grounded Architectural / Outdoor Realism (Warm-Inside / Cool-Outside Split)**: Cool sky/daylight (`6000–8000K`) + sharp `0.6°–1.2°` sun casting geometric window/mullion floor shadows vs warm practical interiors (`2600–3400K` coves/cavities), visible **`5600K` recessed rectangular LED troffers** (`Strength 8–14`) in dark charcoal drop ceilings (`#15161a`), **`2.5–3.5×` overexposed bright doorways** silhouetting incoming threats, and real exterior skyline/trees behind glass (never empty voids).
  - **Mode D — Nocturnal Practical / Dark Optical Macro Stage / True Space**: Localized micro-practical light (`2000–2200K`, `Radius 0.015–0.025m`) against deep teal-navy shadows (`sRGB 6,9,20`); dark warm-mauve anodized **satin reflective macro stage** (`Metallic 0.40–0.55`, `Roughness 0.25–0.34`) reflecting sub-mm heroes beneath; or true **`#020202` pitch-black space (`p05 < 2`)** with `1.018×` Fresnel atmosphere shells.
  - **Grounded Contact Realism**: Every boot, chair leg, sandbag, fiber, and hand MUST cast tight grounded AO/contact shadows (zero floating/pasted look). Shift the exact target impact tile/surface **`+8–12%` warmer/brighter** than neighbors for subconscious gaze guidance with zero HUD clutter.

---

## 1. Tactile Anti-Toy Geometry, Blender 5.x BSDF Material Library & Physical Destruction
Never ship smooth primitive "toy" meshes, flat scalar plastic shaders, alpha-card tears, or intact surfaces during impacts:
- **Multi-Part Beveled Hero Geometry & Lived-In Micro-Detail**:
  - Build every hero prop as a layered assembly with recessed cutouts, fasteners, knurling, serial/brand micro-engravings (`"SUR..."`, `"GOVERNMENT MODEL"`), crisp edge bevels (`bmesh.ops.bevel`, `0.0005–0.003m`, `segments=2–3`), and animated secondary parts (cycling slides, spinning rifled projectiles, sliding hatches, swinging latches, real radial-spinning wheels).
  - **True 3D Fibers & Lived-In Imperfections**: Model shredded/tangled Kevlar, fabric frays, bristles, and stitches as **`50–250+` real beveled 3D curve splines (`0.4–1.0mm`)** casting self-shadows (NEVER flat alpha cards). Add lived-in micro-imperfections (3D sauce smudges on plate rims, grout depth, recessed switch bezels, paperclips).
- **Mandatory 3-Layer Anti-Plastic PBR Shading & Verified `@zackdfilms` BSDF Library**:
  - NEVER assign flat uniform `Base Color` + scalar `Roughness`. Always layer (1) macro color/grime breakup, (2) spatially varying roughness, and (3) micro-surface bump/normal relief:
  - **VDI-30 Pebbled Injection-Molded Plastic (Tools / Dash / Casings)**: `IOR 1.49`, `Roughness 0.30–0.52`, `Coat 0.08`, Object-space `Noise (Scale 450–750, Detail 9)` + `Voronoi Smooth F1 (Scale 1100)` → `Bump (Distance 0.0005m, Strength 0.06–0.45)`.
  - **Micro-Weave Textiles, Knits & Leather**: 1000D basket-weave (`1.8mm` pitch, `Rough 0.78, Sheen 0.40`); denim twill (`Scale 550`, `Rough 0.72–0.92, Sheen 0.35` + real trouser crease normal maps); ribbed knitwear (dual-freq `Wave` ribs, `Rough 0.86–0.95, Sheen 0.45–0.55`); pebbled leather (`Voronoi F1 Scale 350–500`, `Rough 0.44–0.68`); cracked vinyl / scuffed cabinets (`Pointiness + Noise` edge wear).
  - **Precision Metals, Clearcoat & Liquid Mercury**:
    - **Champagne Micro-Gold**: Desaturated `(0.95, 0.76, 0.42)`, `Metallic 1.0`, `Rough 0.10–0.24` (never cartoon yellow).
    - **Anisotropic Steel / Aluminum / Blued Steel**: `Metallic 0.88–0.98`, `Rough 0.09–0.36`, `Anisotropic 0.45–0.65`, mottled smudge breakup; angle flat blued steel (`Coat 0.20`) to catch a crisp two-tone dark-vs-sky reflection split.
    - **Automotive Clearcoat & Lacquer Contrast**: Vehicles `Metallic 0.55–0.70, Rough 0.22–0.28` + **`Coat 1.0, Coat Rough 0.03–0.06, IOR 1.55`**; patent boots & piano lacquer (`Rough 0.05–0.16, Coat 0.90–1.0`) contrasted against matte canvas (`Rough 0.85`).
    - **Liquid Mercury**: `Base (0.92, 0.94, 0.96)`, `Metallic 1.0, Rough 0.015–0.035`, modeled as flattened non-wetting oblate micro-beads (`Z-scale 0.65`, slight undercut) staged over dark wood (`albedo < 0.15`).
  - **Anti-Gore Clinical Tissue, Bone, Wet Organs, Chitin & Food**:
    - **Subcutaneous Fascia**: Desaturated salmon-rose `(0.44, 0.14, 0.18)` + pale fascia streaks, `SSS 0.20`, satin `Rough 0.38–0.50`, `Coat 0.18`, embedded 3D capillaries — **ZERO glossy blood pools**.
    - **Porous Ivory Bone**: Warm neutral `(0.56, 0.54, 0.49)`, matte eggshell `Rough 0.50–0.62`, `SSS 0.10–0.15`, micro-pore `Bump 0.04`.
    - **Wet Organs / Chitin / Wet Food**: Thickness-scaled `SSS 0.20–0.75` + **`Coat Weight 0.65–0.85, Coat Roughness 0.06–0.12, Coat IOR 1.38–1.56`** (brain cortex, beating heart, backlit amber insect chitin, glossy tomato slices) contrasted directly against dry matte crust/bone (`Rough 0.78–0.90`).
  - **3-Layer Internal-Suspension Bio-Gel & Tracked Asphalt**: Gel = `Normal.Z > 0.85` frosted top (`Rough 0.22–0.28`) vs glassy walls (`0.04–0.07`, `IOR 1.36`, shadow-ray bypass) + tinted `Principled Volume` + physically embedded micro-sparkles/filaments. Asphalt = dual roughness (`0.48` polished tire lanes vs `0.72` shoulders) + aggregate bump.
- **4 Material-Accurate Physical Destruction & Penetration Modes (Never Pass Through Intact Planes)**:
  1. **Progressive Hero Deformation**: Projectiles/colliding parts visibly mushroom, flatten, and gather soot/scratches across hits.
  2. **Sheet Metal Puncture**: Outward-bent jagged petaled exit flanges around punctures.
  3. **Drywall / Ceiling Tile Burst**: Torn mineral-fiber flaps, falling crumbs, and directional shadowed gypsum dust clouds from dark scorched craters.
  4. **Concrete / Masonry Shatter**: `25–40` varied irregular beveled angular rigid-body chunks radiating under shallow DOF.

---

## 2. Photoreal Eyes, ECU Facial Micro-Realism, Somatic Acting & Characters (`src/mpfb_characters.py`)
Never ship dark/black eyes, smooth mannequin heads, robotic linear motion, gaping jaws, or generic outfits:
- **Disable Eye & Eyelash Shadow Blocking + Natural Directional Shading**:
  - Set `eye_obj.visible_shadow = False` and `lash_obj.visible_shadow = False` (`caustics_refractive = False` otherwise causes TIR blackout).
  - Always `node.node_tree = node.node_tree.copy()` per actor; warm ivory sclera `(0.95, 0.92, 0.89)`; `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission gated by `InnerOuterLayerColorSwitch` (pupil `0.0` black; let shadow-side eye stay naturally dimmer than key-side eye — never flat plastic white).
  - Replace refractive outer cornea with Camera-ray front-facing `LayerWeight(Fresnel, Blend=0.34)` mixing `Transparent BSDF` + `Glossy BSDF(Roughness=0.014)` (`Backfacing`/non-camera -> `Transparent BSDF`).
  - Add a **`0.8mm` glossy lower-lid wet tear-line meniscus** (`IOR 1.333, Roughness 0.02`) on ECU face shots, and use a `0.42m` softbox `AREA` eye catchlight (`52 W` day / `62 W` night, `diffuse_factor = 0.11–0.28`, `specular_factor = 1.75–1.80`) or motivated overhead rectangular ceiling troffers for natural specular eye glints.
- **ECU Facial Micro-Realism & Groomed Micro-Hair**:
  - Break smooth 3D mannequin tells with **3D multi-strand eyebrow hair cards** (medial upward fan, never painted lines), **1–2mm 3D particle scalp stubble / sparse body hair** on medical/macro skin, subtle nose pores/freckles, dynamic rig-driven **forehead/glabella furrow wrinkles**, and optional nausea/pallor shadow-tint drivers.
  - **Elevated Backlit Flesh SSS**: Push skin `Subsurface Weight 0.22–0.35` (`Random Walk (Skin)`, `Radius (1.0, 0.35, 0.20)`) — and up to `0.50–0.85` on intensely backlit ears/fingertips beside practical flames or macro backlights (`Radius (1.0, 0.22, 0.12)`).
- **Natural Micro-Acting, Somatic Panic & Facial Emotion Arc**:
  - **Living Presence**: Subtle chest breathing, asymmetric blinks (`3f close / 5f open` every `2.5–4s`), and **eye darts (saccades) leading head turns by `4–6 frames`**.
  - **Embodied Somatic Acting**: Propagate impacts along kinetic chains (`hand → shoulder → torso → head`); in 1st-person survival POV, drive panic through white-knuckle grips, involuntary knee tremor, vibrating hands, and head-whip saccades.
  - **Eyelids & Jaw Limits**: Keep `-5.0°` relaxed upper-eyelid open baseline (`orbicularis03`); clamp `jaw <= 14.0°` (speech `8.5°–9.5°`, shock peak `10.5°`) with smile attenuation (`jaw_calm`).
- **Role-Authentic Costumes, Archetype Contrast & Clean Arm Shrink**:
  - Give every cast member a distinct silhouette/palette (wardrobe, hair, footwear) so `1.0–1.5s` cuts never confuse identities; separate subjects from muted architectural walls via saturated accent props or mid-tone wardrobe.
  - Dress characters in authentic uniforms & weathered gear; for civilians use clean closed-neck garments (`mindfront_lusekofta.mhclo` + `mindfront_male_trousers_2.mhclo` + `toigo_ankle_boots_male.mhclo`, never plunging `elvs_male_boho_top1.mhclo`).
  - Include `upperarm`/`lowerarm` (stop before `wrist`/`hand`/`neck`) in `UnderClothes_Shrink` (`-0.011` before `ARMATURE`); unlock `use_connect = False` strictly in `EDIT` mode (`edit_bones`).

---

## 3. Diegetic Visual Storytelling, Minimalist Graphics & Locked `@zackdfilms` Subtitles
- **Default = ZERO Floating 3D Text Plaques (Verified across 10/10 `@zackdfilms` Shorts)**:
  - NEVER clutter cinematic action or medical shots with floating dark boxes or leader-line plaques. Communicate invisible physics through the **6 Proven Diegetic Visual Languages**:
    1. **Animated In-World Mesh Highlight Pulses**: Keyframed `0.8–1.5s` translucent emissive/color pulses directly on the target mechanism or architectural frame synced to narration keywords (`Emission 0.8–1.8`).
    2. **Removed-Cover & Solid Laminated Cutaways**: Physically open/remove covers or render beveled solid cross-sections (`Solidify + Bevel`, showing true `4–8mm` wall thickness) or localized soft-feathered cloth peepholes.
    3. **Surface-Conforming Contours & Internal Vascular/Signal Splines**: Evaluate multi-origin `TexWave(RINGS)` / `SIN` wave contours directly inside hero shaders so waves climb 3D topology; place glowing internal artery/nerve splines (`Emission 4.5–6.0`) inside backlit SSS tissue + optional radially-feathered white coordinate grid (no solid box).
    4. **Diegetic Hazard-Pool Lighting**: Tuck concealed crimson/electric-cyan lamps under failing pedals, inside open spring drums, or over danger intersections to guide attention with zero arrows.
    5. **Razor-Minimal Quantifiers ONLY When Needed**: Thin `1.5–2mm` soft-emissive pastel arrows (`Emission 1.8–2.5`), bare white floating caliper bars (`|← 0.03 mm →|`), bare ticking tabular odometers (`438 → 1,499 TIMES`), or a single palette-breaking crimson angle readout (`10.57°`) framed directly over a natural dark architectural shadow pocket.
    6. **In-World 3D Metaphor & Screen Props**: Flipping 3D calendar for time lapse, salt crystal for sub-mm scale, anatomical silhouette proxy for total-body volume, or live diegetic CCTV monitor playback.
  - **Obsidian Plaque Fallback (ONLY When Explicitly Requested for Engineering HUD/Blueprint Beats)**: Chamfered dark obsidian backing (`Base (0.008, 0.012, 0.020)`, `Rough 0.45`, `visible_shadow = False`), 2-zone `|N.z| > 0.85` metallic text (`Emission 1.35–2.10`), `char_h_ndc >= 0.032–0.042`, `DejaVuSans-Bold.ttf` real math glyphs (`·₁₂²−×→εΦρ`), strictly on `focus_dist ± 0.15m` at `fstop >= 7.1` and `NDC Y >= -0.45`.
- **Pixel-Locked `@zackdfilms` Subtitle Standard (`subtitles/subtitles.ass`)**:
  - **Exact Vertical Lock (`1080×1920`)**: **`Y = 1470–1540 px`** (`center Y ≈ 1502–1505 px` = `78.2%–78.4%` from top = **`NDC Y = -0.560 to -0.568`**), cap height **`56–70 px` (`2.9%–3.65% H`)**.
  - **Typography**: **Natural Sentence Case / Lowercase** (never ALL-CAPS), bold geometric/neo-grotesque sans-serif, **`1–4` word single-line chunks**, pure **`#FFFFFF`** fill + crisp **`3–4 px` solid `#000000` outline** + subtle tight drop shadow, **ZERO background box**, **ZERO flashy multi-color highlight clutter**. Drop captions **`1.0s` early** on silent emotional/visual finales.

---

## 4. Cutaways, Volumetric Optics, Fire/Vapor VFX & Local-Space Shaders (`src/build_*_scene.py`)
- **100% Local-Space Shaders**: Drive `ScanZ`, `BurnZ`, wave contours, peephole masks, bump, and plasma off `ShaderNodeTexCoord.Object` bound to the prop's local root Empty (NEVER World `Geometry.Position`).
- **Preferred Cutaway Hierarchy**:
  1. **Solid Laminated Cutaway (`Solidify` + `Bevel`)** or **Physical Cover Removal** (zero transparent-sorting artifacts).
  2. **Localized Soft-Feathered Peephole Opacity Mask**: Object-Space Empty distance → `MapRange(Smoothstep)` → `MixShader(Transparent, Principled)` to melt an oval/U-window directly through clothing or housings without ghosting the entire subject.
  3. **Hollow Fresnel X-Ray (Internal Skeleton Beats Only)**: Fade clothes/hair/eyes/teeth 100% transparent and shade ONLY `Body` with `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.8))`. Cap flat enclosed glass glow `<= 0.24` (`front_glass <= 0.14` rim-only); disable X-ray (`0.0`) on showcase finales.
- **Distance-Adaptive Ballistic Trails, 3-Layer Fire & Desaturated Hazard Vapor**:
  - **Ballistic Trails**: Morph spaced wavy-displaced hollow cyan vortex tori (macro `<0.6m`, nearest ring `0.25–0.45m` for foreground bokeh) seamlessly into a tight glowing ribbed slipstream streak (mid/wide `>1.5m`).
  - **Organic 3-Layer Fire**: Pair 3D turbulence-displaced flames (3-zone blackbody: blue base → white-yellow core → orange tip; `(1 - Facing)^p * 3D Noise`) with separate warm-backlit grey volumetric smoke (`Principled Volume` clamped low for clean OIDN) and `0.5`-shutter motion-blurred tapered ember streaks.
  - **Invisible Gas / Steam**: Render toxic/invisible gases as restrained **desaturated sage-tinted translucent plumes (`Sat <= 22%`, e.g. `#89aa89`, NEVER neon green)** feathered gently into nostrils/vents.
  - **Open-Ended Beams & Shadow Bypass**: Pass `end_fill_type="NOTHING"` (`cap_ends=False`) on cones/beams (`AddShader(Emission, Transparent)` gated by `Camera Ray * (1 - Backfacing)`). ALWAYS route **`LightPath.Is Shadow Ray -> Transparent BSDF`** on glass (`Transmission > 0.5`), perforated mesh grates, and X-ray shells.
- **Blender 5.3 Traps**: Always index `ShaderNodeMix` typed sockets from `node.inputs[2:]` (`inputs[2], inputs[3]` for `FLOAT`; `inputs[6], inputs[7]` for `RGBA`) — NEVER `[s for s in node.inputs if s.type == "VALUE"]` (catches `Factor` at `inputs[0]`). Append materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`); set `cycles.transparent_max_bounces >= 16`.

---

## 5. Zero-Clipping Hand/Prop Choreography, World-Space Handoffs & Framing QA (`src/verify_framing.py`)
- **World-Space Multi-Phase Handoffs**: Unparent transferring props (pins, casings, surgical bone flaps, dropped tools) into World Space driven by exact evaluated bone/vertex trajectories (`0.000mm` handoff error); hide exited debris via `CONSTANT` visibility keyframes so it never reappears.
- **Clearance, Bounds & Framing**: Audit finger/cuff clearance at peak frames; sample IK/FK at `step=5` + dense `1–3f` impact windows (`~450–550` keyframes, build `< 75s`); assert evaluated enclosure bounds (`|x|`, `|y|`, `max_z`); maintain `src/verify_framing.py` checking all beats in 9:16 NDC clear of the subtitle band (`NDC Y < -0.53`) with **100% PASSED**.

---

## 6. Broadcast Voiceover, 3-Layer Hollywood Foley SFX & Dynamic BGM Arc (`audio/generate_audio.py`)
- **Expressive Neural Voiceover (`edge-tts` — Never Rushed Local Int8)**:
  - Use studio neural voices (`en-US-BrianNeural`, period-appropriate accents); NEVER hard-slice (`[:max_samples]`) speech — use natural comma phrasing + gentle adaptive `atempo <= 1.12x` + generous `timeline.json` windows.
  - **Prosody & Micro-Pause Sculpture**: Insert **`120–220ms` dramatic silence** just before twist/payoff words; subtly vary pace/weight (`+4%` urgency on escalation, `-5%` grounded weight on reveal); apply broadcast vocal polish (`+2 dB @ 120 Hz` warmth, `+2.5 dB @ 3.2 kHz` presence, clean de-ess).
- **Mandatory 3-Layer Hollywood Foley SFX Stack**:
  - Layer every major physical action (gunshot, latch snap, fracture, crash, shatter, surgical click) with **3 distinct frequency bands**: (1) **Sub-bass punch (`40–80 Hz`)**, (2) **Mid physical body/crunch (`200 Hz–2 kHz`)**, and (3) **High metallic/glass/spark transient (`4–12 kHz`)**.
  - Sync impacts within **`±1 frame` (`16 ms`)**, add subtle air-whooshes on whip-pans/cuts, stereo-pan flying debris with pitch randomization, and run a subtle continuous **Room Tone / Ambience Bed** (wind, OR hum, cabin noise, distant city) so pauses never sound dead.
- **3-Act Dynamic BGM Arc & Climax Silence Drop**:
  - Score a custom emotional arc per episode: Beat 1–2 minimalist pulse/sub-drone → Beat 3–5 rising percussive/string tension → **Climax `250–400 ms` total BGM mute (stinger drop)** right at peak shock/impact so Foley SFX hits 10x harder → Beat 6 clean resolution swell.
  - **Broadcast Master Spec**: `48000 Hz` stereo, BGM vocal-pocket EQ cut (`250–3500 Hz`), `-9.5 dB` sidechain ducking under voice, **`-14.0 LUFS`** integrated loudness, true peak **`<= -1.5 dBFS`**, final MP4 audio **`AAC 320 kbps` @ `48 kHz`**, verified against `voice_manifest.json` and `subtitles.ass`.

---

## 7. Default `60 fps` YouTube Shorts → True 4K Unified Modal Cloud Pipeline (`episodes/<name>/`, `.github/workflows/render-episode-4k.yml`)
- **Default = `60 fps` (`1800` frames / `30.0s`)**: Always default new Shorts to `60 fps` for silky motion and YouTube's highest 4K 60fps bitrate tier.
- **Unified Episodes Architecture**: Place every new short in `ssghtc002-sudo/isaac-newton-gravity-prism-3d/episodes/<episode-name>/` and render via `.github/workflows/render-episode-4k.yml` (`-f episode=<name> -f workers=10 -f samples=16 -f upscale_4k=true`), reusing repo Modal secrets and publishing to GitHub Release `<episode-name>-4k` (`<safe_name>_4k.mp4`).
- **10-GPU Parallel Render (`Blender 5.3.0`, Cycles OPTIX + GPU OIDN)**:
  - Render native `1080×1920` (`scale=100%`, `60 fps`; or native `2160×3840` `scale=200%` when requested; use `iter_action_fcurves()` for Blender 5.x Slotted Actions), then output **True 4K (`2160×3840`, `60 fps`)** Lanczos ARRI-Alexa MP4 (`libx264`, `High@L5.2`, `CRF 15`, `yuv420p`, `AAC 320k @ 48 kHz`, `-movflags +faststart`).
- **Mandatory `--draft-preview` Mode (`~$0.25–$0.35`)**:
  - Support `--frame-step` (default `1`) in `build_*_scene.py` and `--draft-preview` in `render_on_modal.py`: renders `scale=67` (`724×1286`), `samples=8`, `--frame-step 2` (`30 fps`, `900` frames) across 10 GPUs -> `<safe_name>_draft_720p.mp4` (`<episode-name>-draft`). Never render all 1800 frames twice at 720p and 4K.
- **ARRI-Alexa Bloom & Warm Cache**:
  - `scale=2160:3840:flags=lanczos` (NEVER `:accurate_rnd=1`); bloom `eq=brightness=-0.52:contrast=2.8,gblur=sigma=22` + `screen:all_opacity=0.20` (1080p: `sigma=12`, `opacity=0.22`).
  - Keep `render_on_modal.py`'s `modal.Image` setup layers byte-for-byte identical to cached `studio_image` (`/opt/newton_repo`) so Modal boots warm and pulls code via `git fetch --depth 1 origin main && git reset --hard origin/main`. Always dry-run the exact `ffmpeg -filter_complex` locally on a `0.2s` clip before pushing.

---

## 8. Strict `1 Agent = 1 Single Focused Task` Crew Rule
- **NEVER assign 2–3 combined roles to one subagent.** Split productions into dedicated single-responsibility agents on non-overlapping files (`Lead Director`, `Camera & Framing`, `Hero Prop / Cutaway`, `Character Animator`, `Environment & Lighting`, `VFX / Destruction`, `Scriptwriter`, `Voice / TTS`, `Foley SFX`, `BGM Composer`, `Subtitles & Master Mix`) with explicit mathematical handoff contracts (world coords, sockets, frame milestones).

---

## 9. Mandatory Modal 720p+ HD Visual QA, Frame-1 Mute Test & V15 `@zackdfilms` Gate
Never push blind to Modal 4K — pass ALL checks first:
1. `python -m compileall -q src` + AST undefined-name check on all Python files.
2. `python src/verify_framing.py` (**100% PASSED**).
3. Live `ffmpeg` 0.2s 4K filter-graph validation with bundled `subtitles/subtitles.ass`, `subtitles/fonts/`, and `-c:a aac -b:a 320k -ar 48000`.
4. Audio audit: `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, 3-layer SFX punch, climax BGM silence drop, room tone bed, zero word truncation.
5. **720p+ HD Full-Quality Cycles Visual Inspection on Modal (`Blender 5.3.0`, `scale >= 67%` → `>= 724×1286`, `samples >= 16`, OPTIX + GPU OIDN)**:
   - Render all 6 beat frames **PLUS a dense consecutive sequence of Beat 1's hook** and visually inspect **EVERY frame with `view_file`**.
   - **V15 `@zackdfilms` Master Cinema QA Checklist**:
     - **Frame-1 Mute Test**: `0.0s` frame sells hero silhouette, stakes, and curiosity in `<0.5s` with sound off.
     - **Tactile Anti-Toy Materials**: VDI-30 pebbled plastic, micro-weave textiles, wet-organ/chitin Coat `0.65–0.85`, brushed/champagne metals, 3D beveled fiber splines, grounded contact shadows — ZERO smooth plastic or alpha-card tears.
     - **Clean Lighting & Zero Plaque Clutter**: Intentional Mode A/B/C/D lighting contrast, zero crushed blacks on clinical shots (`p05 >= 0.28`), zero sclera chromatic fringing, zero unwanted 3D floating plaques, diegetic highlight/cutaway clarity, creamy 3-plane macro DOF (`f/1.4–f/2.4`), and pixel-locked sentence-case subtitles at `NDC Y = -0.560..-0.568`.
     - Fix every visual/acting/lighting flaw and re-verify at `720p` full quality before triggering `--draft-preview` or the 10-GPU 4K render.

---

## 10. Viral Shorts Roadmap Memory (`VIRAL_SHORTS_ROADMAP.md`)
- Next 30 approved episode topics live in [`VIRAL_SHORTS_ROADMAP.md`](VIRAL_SHORTS_ROADMAP.md). On "next video" / "next topic", pick the first `TODO` row, mark `🟡 IN PROGRESS` at start and `✅ 4K (<tag>)` on delivery in the same commit.

---

## 11. Pre-Push & Release Shipping Checklist
- Delete intermediate audio stems (`voice_stem.wav`, `bgm_stem.wav`, `sfx_stem.wav`) keeping `master_audio.wav` + `voice_manifest.json`; delete `src/__pycache__`; add concise episode `README.md` (6-beat table + 4K 60fps / 320k specs).
- Trigger `.github/workflows/render-episode-4k.yml` (`workers=10`, `samples=16`, `upscale_4k=true`), verify `ffprobe` (`2160x3840`, `60/1`, `1800` frames, `30.0s`) and Release `<safe_name>_4k.mp4`, then mark roadmap `✅ 4K`.
