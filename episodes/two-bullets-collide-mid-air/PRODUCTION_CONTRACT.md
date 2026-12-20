# PRODUCTION_CONTRACT.md — S3-04 `two-bullets-collide-mid-air`

## 1. Zero-Clone Visual DNA & Verified Physics
- **Episode Slug**: `two-bullets-collide-mid-air` (`episodes/two-bullets-collide-mid-air/`, builder `src/build_collide_scene.py`).
- **Format**: 9:16 Vertical (`1080×1920` QA / `2160×3840` Native 4K), `60 fps`, `1170` frames (`19.50 s`), Blender 5.3 Cycles `AgX - Punchy`.
- **Verified Ballistic & Metallurgical Science**:
  - Two identical 9×19mm FMJ copper-jacketed lead-core projectiles (`~350 m/s`, `~780 mph` each; `~700 m/s` closing speed) colliding dead-center along a coaxial line undergo intense plastic deformation in `< 0.1 ms`.
  - Soft lead (`Pb`, yield strength `~14 MPa`) behaves nearly hydrodynamically under gigapascal impact stress, extruding radially outward while the thin gilding-metal copper jacket peels back into ragged petals.
  - Intense contact pressure shears away surface oxide films and drives clean lead crystal planes within interatomic bonding distance, causing **solid-state cold-welding** into one unified lead-and-copper mass (as famously seen in fused Civil War / Gallipoli mid-air bullet collisions).
  - By conservation of linear momentum (`+m·v + (-m·v) = 0`), horizontal momentum cancels to zero; the fused lump drops straight downward under gravity (`g = 9.81 m/s²`).
- **Lighting Mode A/D Hybrid**: Deep Charcoal-Indigo High-Speed Ballistics Chronography Tunnel (`(0.014, 0.022, 0.036)`) with softly glowing recessed optical chronograph light gates in bokeh + 4K `studio_small_09.exr` HDRI IBL (camera rays gated to dark tunnel enclosure so metals gleam without whiteout). High-contrast warm copper key vs cool-slate rim lighting. All `AREA`/`POINT` lights enforce `visible_camera=False, visible_glossy=False, visible_transmission=False`.
- **Hero Money-Shot**: Symmetric dead-center mid-air head-on bullet crush (pure `Emission + Transparent` AgX molten amber-gold radial spark flare + delicate feathered pressure shock-ring + ragged copper jacket peeling) → in-place macro cutaway glowing amber pressure contours & cold-weld seam-vanish flash → sculpted single fused butterfly pancake dropping straight down onto the brushed-steel chronograph tray right above neutral matte-silver laser-etched `GOYAL S MO` (`Emission = 0`).

## 2. Exact Locked Verbatim Voiceover (`en-US-BrianNeural`, `rate=+0%`)
> "If two bullets hit dead-center in mid-air, they don't bounce off each other. Both lead cores slam together at hundreds of miles per hour, crushing flat in a fraction of a millisecond. The extreme pressure forces their metal atoms together so hard they cold-weld—fusing both bullets into one solid lump of lead that drops straight to the ground."

| Segment | Window (`s`) | Text |
|---|---|---|
| `s1_dead_center` | `0.08 .. 3.60` | If two bullets hit dead-center in mid-air, they don't bounce off each other. |
| `s2_cores_crush` | `3.65 .. 9.52` | Both lead cores slam together at hundreds of miles per hour, crushing flat in a fraction of a millisecond. |
| `s3_cold_weld` | `9.60 .. 13.60` | The extreme pressure forces their metal atoms together so hard they cold-weld— |
| *(Digital Silence)* | `13.60 .. 13.90` | Exact `300 ms` (`18f`) digital silence (`peak = 0.00000`) right before cold-weld lock! |
| `s4_fused_drop` | `13.92 .. 18.30` | fusing both bullets into one solid lump of lead that drops straight to the ground. |

## 3. Single-Scene Continuous World & Shot Architecture (`f=1..1170`)
| Subshot | Frames | Seconds | Camera & Action |
|---|---:|---:|---|
| `1A_macro_converge` | `1..78` | `0.00–1.30` | Macro Mute-Test (`74→80mm, f/4.5`): twin real `bullet_9mm_parabellum.glb` FMJ bullets screaming toward `X=0` with thin feathered Fresnel Mach cones (`alpha<=0.11`). |
| `1B_pre_contact_impact` | `79..221` | `1.32–3.68` | Hard cut (`f=78` `CONSTANT`) to front-3/4 tension (`54→64mm, f/5.0`): twin opposing Ransom test-barrel muzzles framing edges, chronograph rail + `GOYAL S MO` below, millimeter-before-contact slow-mo. |
| `1C_impact_crush_orbit` | `222..570` | `3.70–9.50` | Dynamic orbit (`64→80mm, f/5.6`): dead-center slam (`f=222`), molten amber radial spark flare + shock-ring, multi-stage symmetric crushing & ragged copper petal peel. |
| `2_cutaway_cold_weld` | `571..836` | `9.52–13.93` | Intimate macro cutaway (`80→90mm, f/6.3`): two flattened lead cores pressed together under glowing amber `TexWave` pressure contours → `300 ms` silence → `f=834` crystalline cold-weld seam vanish flash (zero cartoon atom balls!). |
| `3_seal_gravity_drop` | `837..1170` | `13.95–19.50` | Pullback + vertical tracking follow (`90→60mm, f/5.2`): cutaway seals onto single sculpted fused pancake lump (`f=846..888`) → drops straight down (`f=978..1058`) onto brushed-steel tray → double bounce & settle above `GOYAL S MO`. |

## 4. Real Assets & Audio Palette
- **3D Assets**: `episodes/two-bullets-collide-mid-air/assets/bullet_9mm_parabellum.glb` (`"bullet"` sub-mesh ONLY); 4K `studio_small_09.exr` HDRI; 2K AmbientCG PBR (`Metal009`, `Metal048B`, `Metal032`, `Concrete033`).
- **Orchestral BGM (`audio/samples/bgm_two_bullets_collide_mid_air.ogg`)**: FluidSynth (`FluidR3_GM.sf2`) deep contrabass/cello strings, sub-brass swells, and pulsing synth-strings with exact `300 ms` digital silence (`f=816..834`, `peak = 0.00000`) into a resonant low-brass & string lock chord.
- **Foley (`audio/gen_sfx.py`)**: 100% real CC0 WAVs from `assets/sfx_library/` (`0` synth violations), voiceover-first mix (`-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `vo_sfx_snr_db >= +6.5 dB`).
