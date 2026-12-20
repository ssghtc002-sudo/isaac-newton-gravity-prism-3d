# PRODUCTION CONTRACT — S3-02 `can-knights-armor-stop-bullet`

## 1. Zero-Clone DNA & Visual Lock
- **Episode Slug**: `can-knights-armor-stop-bullet` (Series 3, Episode 02)
- **Format**: 9:16 Vertical (`1080×1920` QA / `2160×3840` Native 4K60), `60 fps`, **`1140` frames (`19.00 s`)**, Blender 5.3.0 Cycles `AgX - Punchy`.
- **Lighting Mode**: **Mode D — Torchlit Dark Stone Medieval Armory Vault** + Indoor 4K `studio_small_09.exr` HDRI (`rot_z=136°`, clamped `<= 1.30`, zero outdoor sky reflections). Warm flickering 2300K wall brazier amber rims vs crisp cool `5800K` forged-steel key + dedicated cutaway ribcage key (`f=841..1140`). **ALL `AREA` & `POINT` lights strictly `visible_camera=False, visible_glossy=False, visible_transmission=False`**.
- **Hero Money-Shot (`Beat 2B`, `f=841..1060`)**: In-place CNC solid beveled cutaway slices cleanly into the 3mm forged Gothic steel breastplate & quilted gambeson padding, exposing the deep 16.5mm inward-flexing steel dent slamming concentric crimson-amber blunt-trauma shockwaves straight into the real Z-Anatomy ivory ribcage — visibly flexing & snapping 2 central ribs with glowing crimson stress fractures.
- **Sonic Palette**: FluidSynth (`FluidR3_GM.sf2`) C-Minor Medieval Brass (French Horns/Low Brass/Tuba), Bowed Low Cello Ostinato, and War Timpani/Taiko (`audio/samples/bgm_can_knights_armor_stop_bullet.ogg`) with exact **`300 ms` digital silence (`peak = 0.00000`)** at `f=822..840` (`13.700s..14.000s`) right before `"He doesn't."`, paired with 100% real CC0 WAV Foley (`0` synth violations).
- **In-World Branding**: Neutral matte brushed silver extruded 3D **`GOYAL S MO`** (`Emission = 0.0`) mounted flush on the front-3/4 angled steel base plaque of the heavy forged-steel armor stand (`Z = -0.236`, 100% unclipped & well above the subtitle band).

## 2. Verified Physics & Dimensions
- **Projectile**: 9×19mm Parabellum 115 gr copper-jacketed soft lead-core FMJ (`9.2 mm` dia × `15.5 mm` len, ~360 m/s, ~480 J kinetic energy).
- **Armor**: 15th/16th-century Gothic/Maximilian curved fluted steel breastplate (`3.0 mm` forged medium-carbon steel at medial chest ridge, globose convex curvature + tapul ridge). Thick convex plate flattens the soft lead core into a broad splayed mushroomed pancake (~17 mm dia × ~3.4 mm thin) and distributes shock laterally without perforation, leaving a deep ~16.5 mm concave proof dent.
- **Behind-Armor Blunt Trauma (BABT)**: Even without penetration, rapid inward steel wall deflection (~16–23 mm dynamic peak) transfers concentrated impulse through the thin quilted linen gambeson directly into the anterior sternum and central ribs, causing painful rib flexing and stress fractures ("like a sledgehammer").

## 3. Exact Locked Verbatim Voiceover Script (`en-US-BrianNeural`, `rate=+0%`, `atempo=1.000`)
> "A 9mm bullet fires straight at a medieval steel breastplate. The curved chest plate is forged thick enough to flatten the soft lead tip and spread the shock sideways. The bullet never punches through—it only leaves a deep dent. You'd think the knight walks away fine. He doesn't. That impact still slams into his ribs like a sledgehammer."

## 4. Single-Scene Continuous World & `EV` Timeline (`FPS = 60, TOTAL_FRAMES = 1140`)
| Subshot | Frames | Time (s) | Key `EV` Milestones | Camera & Visual Action |
|---|---|---|---|---|
| `1A_macro_bullet_approach` | `1..78` | `0.00–1.30s` | `gunshot_fire=6`, `hook_bullet_whiz=14` | Macro mute-test (`66→72mm, f/5.6`) riding beside spinning 9mm FMJ (`"bullet"` sub-mesh, dull lead base, feathered Mach wake) streaking toward curved steel ridge. |
| `1B_breastplate_impact` | `79..216` | `1.32–3.60s` | `bullet_plate_impact=192`, `sparks_burst=193` | Front-3/4 arc (`40→44mm, f/6.3`) revealing full fluted Gothic breastplate, leather straps, anatomical gel/ribcage torso & `GOYAL S MO` stand; bullet slams at `f=192` with pure `Emission+Transparent` AgX amber spark streaks. |
| `1C_flatten_shockwave` | `217..534` | `3.62–8.90s` | `lead_flatten_peak=336`, `shockwave_spread_peak=456` | Slow-mo macro orbit (`52→46mm, f/5.6`): `PancakeFlatten` squashes bullet into splayed lead-copper pancake; `ProofDent` punches 16.5mm concave dent (zero hole); radial cyan-amber shockwaves spread sideways across flutes. |
| `1D_deep_dent_drop` | `535..720` | `8.92–12.00s` | `pancake_detach=556`, `pancake_land_base=644` | Tracking pull-out (`44→40mm, f/6.3`): crushed pancake drops cleanly in world-space onto forged-steel stand base shelf, showing intact deep dent. |
| `2A_false_safety` | `721..840` | `12.02–14.00s` | `bgm_silence_start=822`, `bgm_resume=840` | Heroic tightening push (`40→44mm, f/6.3`) over intact dented plate & `GOYAL S MO` into exact `300 ms` digital silence (`0.00000`) before `"He doesn't."` |
| `2B_xray_rib_trauma` | `841..1060` | `14.02–17.67s` | `cutaway_slice_open=841`, `dent_flex_slam=872`, `trauma_wave_hit_ribs=912`, `rib_crack_snap=946` | In-place CNC solid beveled cutaway + crystal-clear single-sided X-ray gel (`46→52mm, f/5.6`): inward steel dent slams crimson-amber trauma waves into real Z-Anatomy ivory ribs, visibly flexing & cracking 2 central ribs with glowing crimson fracture veins. |
| `3_payoff_intact_glow` | `1061..1140` | `17.68–19.00s` | `payoff_pullback=1061`, `payoff_settle=1110` | Smooth pull-back (`43→39mm, f/6.3`): intact dented breastplate with subtle Fresnel X-ray chest window showing glowing rib trauma inside + crushed lead pancake resting on stand base beside `GOYAL S MO`. |

## 5. Real Asset Provenance
- **9mm Projectile**: `assets/bullet_9mm_parabellum.glb` (`"bullet"` sub-mesh ONLY; casing/powder/primer stripped).
- **Human Ribcage + Sternum + Costal Cartilage**: `assets/zanatomy_thorax.glb` (Z-Anatomy CC-BY-SA, 30k+ poly anatomical thoracic skeleton).
- **HDRI & 2K PBR Maps**: `studio_small_09` 4K `.exr` (Poly Haven), `Metal009` / `Metal032` / `Leather027` / `Fabric026` / `Rock035` 2K PBR (AmbientCG CC0).
- **Real Foley WAVs**: 100% genuine recorded CC0 1.0 WAVs from `assets/sfx_library/` via `src/studio_sfx_engine.py` (`0` synth violations).
