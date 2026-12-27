# Reference 02 — Photoreal Environments, Architectural Micro-Detail, Kelvin Lighting, Gobos & AgX Post (Blender 5.3)

Synthesized from live Blender 5.3 Cycles OptiX audits of `src/studio_cinema_lookdev.py`, `src/studio_compositor.py`, `src/studio_v4_cinema.py`, and all 10 `S3-12..S3-21` episode environments.

---

## 1. Architectural Micro-Detail & Environment Realism (`src/studio_arch_kit.py`)

### Exact V4 Bugs to Eliminate
- `studio_cinema_lookdev._splice_ao_base()` **skips `Env_*` room walls/floors** — leaving rooms looking like sterile, untextured CG boxes.
- `bevel = 0.0` razor knife edges on walls, countertops, frames, credenzas, and shelves.
- Flat 1-bar baseboards, zero outlets/switches/vents/power cords, empty `p20 BackCredenza` & `p21 BackToolCounter`/pegboard (no hooks), `p15 ScoreMon` ignoring `v4_alley_scoreboard.png`, procedural noise-ramp paintings (`p12`/`p16`), and flat walls `1.0–1.5m` behind hero with zero foreground bokeh frame.

### Universal Architectural Craft Standard
1. **Zero Knife Edges (`1–5mm` Real Highlights)**:
   - Apply `Bevel(width=0.0015–0.005m, segments=2–3)` + `WeightedNormal(keep_sharp=True)` on all furniture, trims, doorframes, rails, tables, and countertops.
   - Splice **`ShaderNodeBevel(radius=0.002–0.004m, samples=4)`** into the `Normal` chain of large architectural shell walls, columns, concrete curbs, and vault doors so grazing key/rim light catches a soft real highlight.
2. **Modular Studio Trim & MEP Kit (`src/studio_arch_kit.py`)**:
   - **2-Step Baseboards + Shoe Molding**: `115mm` main board + `18mm` stepped cap + `14mm` quarter-round shoe touching floor cleanly (`0.0mm` gap).
   - **2-Tier Crown Molding & Casings**: `70mm` door/window casings with `3mm` shadow reveal + sill apron.
   - **Real Wall Hardware (Instant Subconscious Photorealism)**: Duplex wall outlets (`Z = 0.32m`), rocker light switches (`Z = 1.18m`), louvered HVAC registers, EMT galvanized conduit + junction boxes (workshops/vaults/alleys), and draped power cords (`Curve r = 2.5mm`) behind bedside lamps, clocks, and monitors.
3. **Auto-Spliced `Env_*` Surface Weathering & Oren-Nayar**:
   - Remove the `Env_*` exclusion! Auto-splice onto ALL architectural matte walls, drywall, plaster, concrete, tile, and painted wood:
     - **Contact Dirt / Corner Grime**: `ShaderNodeAmbientOcclusion(distance=0.22–0.35m, samples=8, only_local=False) * TexNoise(Scale=6–14)` multiplying `Base Color` (`0.68–0.84` in corners) and raising `Roughness` (`+0.08`).
     - **Floor-Level Scuff Gradient**: World/local `Z = 0.00..0.32m` smoothstep darkening + roughness variation (`±0.09`) near baseboards, doors, and high-traffic paths.
     - **Oren-Nayar Plaster/Paint**: Set **`Diffuse Roughness = 0.65–0.90`** on all matte architectural paint, drywall, concrete, stone, and brick.
4. **9:16 Three-Plane Cinema Depth Architecture**:
   - **Foreground Soft Bokeh (`|NDC X| = 0.76..1.0`, `0.35–0.65m` from lens)**: Doorframe edge, hanging lamp cord, chair back, stack edge, or foliage silhouette — **parented to camera rig OR physically placed in world**, NEVER a one-frame snapshot (`studio_v4_cinema.py:274` bug!).
   - **Midground Hero Plane**: Clean separation (`>= 1.8m` recess to rear wall whenever possible) with dedicated practical pool.
   - **Background Practical Storytelling**: Real 2K framed photography/art (never noise-ramps), populated shelves/credenzas/pegboards with hooks & cords, and motivating practicals (lamps, sconces, neon, backlit blinds).

### Per-Room Set Dressing Checklist
- **Bedrooms (`p12` Pillows, `p16` Mattresses)**: 2-step baseboards + outlets + lamp cords, real 2K framed photographic art (`Non-Noise`), pleated lamp shade with warm `2600K` translucent glow, plush layered duvet/throw with folds, nightstand clutter (alarm clock, book, ceramic mug).
- **Workshop (`p21` Nokia)**: Pegboard populated with curved metal hooks + real wrenches/pliers/screwdrivers, EMT conduit + duplex outlet strip, sawdust/oil grime on benchtop, magnetic parts tray, overhead shop fluorescent tube with metal reflector cage.
- **Bank Vault (`p19` Gold)**: Cast-steel bolted wall panels with `ShaderNodeBevel(4mm)` seams, brushed steel safe-deposit drawers with numbered brass plates & keyholes, overhead recessed LED downlights + floor seam grime.
- **Bowling Alley (`p15`)**: UV-mapped overhead `ScoreMon` displaying `v4_alley_scoreboard.png`, lane wood **oil-pattern roughness gradient** (`0.12` front oiled approach → `0.26` dry backend hook zone) + crisp gutter returns + ball return rack + warm neon/pin-deck wash.
- **Backyard Patio (`p18` Soda)**: Scored concrete expansion joints (`8mm` beveled V-grooves with dark dirt/moss AO), per-board wood fence hue/value/tilt jitter (`±1.5°`, `±12%` brightness), layered 3D foreground/background trees & bushes (zero flat green planes), sunlit slatted pergola casting real dappled shadows.
- **Casino / Card Room (`p20`)**: Framed wall wainscot moldings + brass picture sconces (`2400K`), populated `BackCredenza` (crystal decanter, rocks glasses, wood coasters, brass tray), tufted leather booth backing, green/burgundy baize table rail with brass studs.

---

## 2. Cinema Lighting: Native Kelvin Blackbody, Flagged Ratios, Gobos & Bounded Shafts

### Exact Blender 5.3 Lighting Law
1. **Native Kelvin Blackbody (Kill Fake RGB Light Tints)**:
   - On every `LIGHT` data block: `ld.use_temperature = True; ld.color = (1.0, 1.0, 1.0)`.
   - Use natural physical contrast pairs: **Warm Key/Practical `2600–3200K`** (tungsten/lamp/late sun) vs **Cool Fill/Sky/Rim `6000–7200K`** (open sky/fluorescent/moonlight) or Daylight `5400K` vs Amber `2900K` bounce.
2. **Cinema Contrast Ratios & Skin Exposure Target**:
   - **Portrait / Daylight / Clean Lab**: **`3:1`** key-to-fill ratio.
   - **Noir / Vault / Workshop / Action**: **`4:1–6:1`** key-to-fill ratio.
   - Keep Hero Face linear diffuse luminance inside **`0.22–0.58`** (midtones rich, never clipped orange or muddy dark).
3. **Flagged Area Lights, Portals & Light Linking**:
   - Tighten key/rim `AREA` lights with **`spread = math.radians(30–55)`** (behaves like cinema softboxes with egg-crate grids — prevents flat milky room wash!).
   - Set **`ld.cycles.is_portal = True`** (on `AreaLight.cycles`, NOT `ld.is_portal`!) on HDRI-backed window area portals for clean interior bounces at low spp.
   - Use **Cycles Light Linking** (`ob.light_linking.receiver_collection`) on `V3_CinemaCoolRim`, `WarmAccent`, and the `10:30` Eyes-Only pinpoint catchlight. *(Avoid `blocker_collection` where simple geometry/spread works — keeps ray traversal fast.)*
   - Always set **`ob.visible_glossy = False` and `ob.visible_transmission = False`** on large fill softboxes facing glass, soda cans, resin, or glossy walls.
4. **Zero-Geometry Cycles `SPOT` Gobos (Instant Hollywood Depth)**:
   - Add an unlit/textured `SPOT` light (`use_nodes = True`) projecting blinds, tree canopy leaves, or workshop window mullions across walls & hero chest:
     - `TexCoord.Normal -> Mapping -> TexWave / TexImage(gobo) -> MapRange -> Emission`
     - Control gobo edge crispness cleanly via **`ld.shadow_soft_size = 0.015–0.04m`** (smaller = sharper Venetian blinds / leaf shadows; zero extra shadow-caster mesh overhead!).
5. **Bounded Volumetric Light Shafts (Zero Grey Fog Wash)**:
   - Never attach `Principled Volume` to the World shader! Enclose shafts strictly in a tight **bounded box mesh** (`visible_shadow=False`, `Principled Volume`: **`Anisotropy = 0.70–0.78`**, **`Density = 0.004–0.010`**, modulated by soft 3D `TexNoise(Scale=1.5)`).
   - **CRITICAL**: Set **`light_obj.visible_volume_scatter = False`** on ALL non-shaft fills, rims, and bounce lights so ONLY the hero sun/window/overhead beam illuminates the dust shaft!
   - **Blender 5.3 Volume Speed Lock**: `scene.cycles.volume_biased = True`, `volume_step_rate = 2.0–2.5`, `volume_max_steps = 64`, `volume_bounces = 0` on thin dust beams.

---

## 3. AgX Color Management & Optical Film Post-Processing (`src/studio_compositor.py`)

### Exact V4 Bugs to Eliminate
- Double `setup_agx_compositor()` invocations overwriting settings inconsistently.
- Pixel-absolute Vignette blur `(260, 260)` shrinks/grows weirdly between `720p`, `1080p`, and `4K`.
- Missing optical Halation and missing micro film grain (leaving OIDN-denoised faces slightly "waxy-digital").

### Exact V5 AgX + Optical Compositor Graph (Single Pass, Blender 5.3 `scene.compositing_node_group`, `CPU`)
1. **Scene-Matched AgX Look Split**:
   - **Daylight / Patio / Portrait / Clean Bright Sets**: `AgX - Medium High Contrast` (protects warm skin midtones & highlights from over-crushing).
   - **Noir / Vault / Workshop / Casino / Alley**: `AgX - Punchy` (deep velvety blacks & crisp metallic highlights).
2. **Clamped Optical Fog Glow (Glare #1)**:
   - `CompositorNodeGlare` (`FOG_GLOW`): `Threshold = 1.40–1.60`, `Smoothness = 0.40`, `Clamp = True`, **`Maximum = 8.0`** (prevents nuclear firefly bloom on muzzle flashes or gold speculars!).
3. **True Parallel 35mm Optical Halation (Glare #2 — Pre-AgX Linear)**:
   - Branch raw `Render Layers -> Image` into a second `FOG_GLOW` Glare (`Threshold = 1.75–2.20`, `Size = 0.24–0.32`, **`Tint = (1.0, 0.18, 0.04, 1.0)`** crimson-amber) and composite its isolated **`outputs["Glare"]`** (NOT `Image`!) via `Mix(ADD, Fac = 0.07–0.12)` back onto the linear image before output! Instant subtle Kodak film edge-bloom around muzzle sparks, practical lamps, neon, and rimmed metal.
4. **Resolution-Scaled Soft Vignette**:
   - Compute `blur_px = round(0.24 * res_x * res_percentage / 100.0)` dynamically so `720p`, `1080p`, and `4K` render identical vignette softness (`Mix MULTIPLY Fac = 0.14–0.22`).
5. **Animated Shadow-Weighted 35mm Micro Film Grain (Kills OIDN Plastic Skin!)**:
   - In Blender 5.3 `CompositorNodeTree`, wire **`CompositorNodeImageCoordinates.Pixel`** into `ShaderNodeTexWhiteNoise(noise_dimensions='3D', W=#frame)` mapped around `0.0` (`-0.5..+0.5`), weighted subtly toward shadows/midtones (`1.0 - 0.55 * clamp(RGBToBW(Image), 0, 1)`), and blended via `Mix(ADD)` at **`Fac = 0.010–0.015`**.
   - **Zero** `Lens Distortion` on faces (`<= 0.002`; max `0.004–0.006` on wide action shots only).
