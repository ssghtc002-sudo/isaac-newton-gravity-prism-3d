# PRODUCTION_CONTRACT — How a Hole in Your Yard Becomes a Nuclear Power Plant (15s Full HD)

- **Episode Slug**: `backyard-nuclear-plant`
- **Format**: `1080×1920` (9:16 Full HD, Direct Cycles `scale=100%` + optional Native 4K `scale=200%`), `60 fps`, `900` frames (`15.00 s`)
- **Render Engine**: Blender 5.3.0 Cycles (`OPTIX` + GPU `OIDN`), 16-bit PNG intermediate frames, scene-referred `AgX - Punchy` compositor (`Fog Glow` halation, subtle cool-shadow/warm-highlight lift-gain, zero chromatic aberration on closeups)

## Creative DNA (Zero-Clone Lock)
1. **Lighting Mode**: **Mode C — Bright Sunny Suburban Daylight** (`autumn_field_puresky` 32-bit `.exr` HDRI + crisp `0.8°` sun casting mowed-yard and cutaway-trench shadows), contrasted against vivid subterranean reactor thermal glow and electric-blue **Cherenkov radiation** in the spent fuel pool.
2. **Hero Signature Money-Shot**: Deep glass-cutaway **Spent Fuel Pool** (`Beat 2`, `5.75–8.75s`) illuminating submerged fuel assemblies in luminous Cherenkov blue (`#148BFF`) with crystal water caustics and rising micro-bubbles, followed by the iconic **CC0 `garden_gnome`** macro holding a glowing fingertip-sized UO₂ pellet beside a heap of coal (`Beat 3B`).
3. **CC0 2K PBR & 3D Asset Roster (`src/cc0_assets.py` + `studio-cc0-volume`)**:
   - HDRI: `autumn_field_puresky` (2K `.exr`)
   - PBR Materials: `leafy_grass`, `brown_mud_03`, `concrete_floor_worn_001`, `concrete_layers_02`, `metal_plate`, `roof_09`, `wood_table_worn`
   - 3D Models: `garden_gnome`, `tree_small_02`, `Barrel_01`
4. **Diegetic Storytelling**: Zero floating 3D text plaques; physics communicated via solid beveled cutaways, animated U-tube heat exchangers, volumetric vapor/steam, Cherenkov blue pool illumination, gnome scale comparison, and glowing electrical grid pulses lighting the town.
5. **Pixel-Locked Subtitles**: Natural sentence case, `1–4` words single-line chunks, `#FFFFFF` fill + `4 px` `#000000` outline, `DejaVuSans-Bold.ttf`, locked at `Y ≈ 1502 px` (`NDC Y = -0.562`).

## 5-Beat Shot & Audio Timeline (`900` frames @ `60 fps`)
| Beat | Time (s) | Frames | Visual Action | Key Audio / Foley Event |
|---|---|---|---|---|
| **1A — Core Drop** | `0.00–1.50` | `1..90` | Excavated backyard pit cutaway; glowing uranium core & plunging control rods | Sub-bass reactor thrum + heavy metallic rod lock (`f=68`) |
| **1B — Two Loops** | `1.50–3.25` | `91..195` | Cutaway U-tube steam generator boiling secondary loop -> spinning turbine | Pressurized water boil + rising turbine whine (`f=105`) |
| **1C — Dome Seal** | `3.25–5.75` | `196..345` | Pipe flange vapor burst -> massive 4-ft concrete containment dome drops & seals | Steam hiss (`f=200`), `300ms` BGM mute (`f=264..284`), heavy concrete slam (`f=278`) |
| **2 — Cherenkov Pool** | `5.75–8.75` | `346..525` | Deep glass spent-fuel pool; submerged fuel rack erupts in Cherenkov blue glow | Deep water submerge + crystalline harmonic Cherenkov hum (`f=420`) |
| **3A/3B — Tower & Gnome** | `8.75–12.25` | `526..735` | Hyperbolic cooling tower rises with white steam -> CC0 gnome with pellet vs coal | Massive concrete rise (`f=528`), steam whoosh (`f=592`), playful sparkle glint (`f=665`) |
| **4 — Town Grid Finale** | `12.25–15.00` | `736..900` | Rising crane pullback, fence/pylon rise, golden energy pulses light whole town | Electrical arc zip (`f=768`), warm town power-up chord (`f=818`) |
