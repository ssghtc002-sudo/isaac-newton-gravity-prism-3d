# PRODUCTION CONTRACT — `prince-ruperts-drop` (V17 Native 4K)

**Title:** A Bullet Shatters Against This Glass — Until You Flick Its Tail
**Format:** Native 4K (`2160×3840`), 9:16 Vertical, `60 fps` (`1800` frames / `30.0s`), Cycles AgX 16-bit
**SSOT:** [`src/prd_contract.py`](src/prd_contract.py) | **Audio Version:** `v1` (`-14.0 LUFS`, `AAC 320k @ 48 kHz`)

---

## 1. Zero-Clone DNA
- **Lighting Mode:** **Mode D — Nocturnal Optical Polariscope Studio**
  - 32-bit `.exr` HDRI IBL: Poly Haven `studio_small_09` (2k `.exr`) via `cc0_assets.apply_hdri_world`.
  - Deep charcoal-indigo camera backdrop: `linear (0.008, 0.012, 0.022)` (`LightPath.Is Camera Ray` gated).
  - Optical glass accenting: crisp `6500K` rim backlight to reveal Blender 5.3 native `Dispersion` caustics and refractions; warm `2600K` molten-glass furnace practical in Stage 2 (`+40 m` X-isolated).
  - Compositor: `setup_agx_compositor(mode="cinema", vignette_factor=0.18, dispersion=0.0)` (CPU linear-light `Fog Glow`, zero chromatic aberration on macro glass edges).
- **Hero Money-Shot:** High-velocity bullet shatters into copper/lead dust against an intact Dispersion-glass teardrop → `1,100°C` molten water quench → optical polariscope `100,000 PSI` cyan compressive / crimson tensile cutaway → steel Pliers pinch hair-thin tail → Mach-5 (`4,000 mph`) Voronoi supersonic powder detonation!
- **Narrative Angle:** In-medias-res `0–3s` shock hook (bullet explodes on glass) → `5–10s` thermal-quench origin → `10–15s` `100,000 PSI` polariscope stress cutaway & crack-deflection re-hook → `15–20s` exposed tail-fuse reveal & Pliers snap → `20–25.5s` Mach-5 fracture ride & powder explosion → `25.5–30.0s` rising dust reveal & exact `< 1e-9` whip-pan loop back to Frame 1.
- **Sonic Palette:** Hybrid CC0/PD WAV samples + 3-layer procedural Foley (`40–80 Hz` sub, `200 Hz–2 kHz` ceramic/glass transients, `4–12 kHz` high-frequency crystalline shimmer & copper sparks), optical lab room-tone bed, `367 ms` pre-detonation BGM mute (`EV["bgm_silence_start"]=1332 .. EV["bgm_resume"]=1354`), `en-US-BrianNeural` 104-word narration ending at `28.65s` (`1.35s` silent visual loop).

---

## 2. Verified Physics (Purdue University / Hillar Aben 2017)
- **Surface Compressive Stress:** `400–700 MPa` (`~100,000 PSI`) locked in the bulbous head skin during rapid water quenching.
- **Compressive Outer Armor Depth:** `~10%` of the head diameter — forces external impact cracks to deflect sideways parallel to the outer surface instead of penetrating inward.
- **Interior Tensile Core:** `300–400 MPa` residual tension trapped inside the head and extending down the thin tail.
- **Catastrophic Failure Velocity:** Pinching the thin tail breaks through the shallow compressive layer into the tensile core, launching self-bifurcating fracture waves at `1,450–1,900 m/s` (`~4,000 mph` / `Mach 5`), pulverizing the entire drop in microseconds.
- **Studio Macro Scale (`2.5×`):** Optical bench at `Z = 0.0`; drop horizontal along `+X` at `Z = 0.16 m` (`nose X = -0.105`, `head Ø = 60 mm` at `X = -0.075`, `tail tip X = +0.215`, mid-neck clamp at `X = +0.055`); Stage 2 Quench Bench isolated at `X = +40.0 m`.

---

## 3. Verified Real CC0 / Blendkit Assets (`ASSET_IDS`)
| Role | Source | Asset ID / Slug | Notes |
| :--- | :--- | :--- | :--- |
| Studio Reflections HDRI | Poly Haven | `studio_small_09` (2k `.exr`) | Softbox highlights on Dispersion glass |
| Optical Bench Top PBR | Poly Haven | `slate_floor` (2k PBR) | Dark obsidian-slate bench (`box_projection=True`) |
| Optical Clamp & Mount PBR | Poly Haven | `metal_plate` (2k PBR) | Machined anodized optical steel clamp |
| Stage 2 Molten Heater | Blendkit (CC0) | `1caec4c8-f008-4db1-9b0f-ae150a7bd8b4` | Brass Blowtorch at `(39.84, 0.02, 0.31)` |
| Stage 2 Quench Vessel | Blendkit | `9c18c6cf-7adb-4a8b-8bd2-401895aa4c3d` | Glass Lab Beaker at `(40.0, 0.0, 0.0)` |
| Tail-Pinch Pliers | Blendkit (CC0) | `dd3d4185-4954-48f0-a847-8858d0929404` | Articulated steel Pliers at tail tip |

---

## 4. 6-Beat & 13-Subshot Master Breakdown (`1800f` @ `60 fps` = `30.0s`)
| Beat | Subshot | Frames | Time (s) | Stage | Visual Action & Camera Grammar | Key `EV` Milestones |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1** | `1A` | `1–78` | `0.0–1.3` | S1 | Macro Mute Test push-in: copper bullet racing toward glistening glass head | `bullet1_launch=1` |
| **B1** | `1B` | `79–192` | `1.3–3.2` | S1 | Impact orbit: bullet flattens & explodes to copper/lead dust on intact glass | `bullet1_impact=92`, `bullet1_shatter=96` |
| **B1** | `1C` | `193–300` | `3.2–5.0` | S1 | Whip-cut macro push-in to hair-thin tail as steel Pliers tease jaws shut | `pliers_tease_in=210` |
| **B2** | `2A` | `301–450` | `5.0–7.5` | S2 | `+40 m` Quench Bench: Brass Blowtorch melts `1,100°C` glass dripping toward beaker | `molten_drip_start=355` |
| **B2** | `2B` | `451–600` | `7.5–10.0` | S2 | Underwater quench orbit: outer cyan shell freezes solid while orange core contracts | `water_plunge=455`, `skin_freeze_peak=545` |
| **B3** | `3A` | `601–750` | `10.0–12.5` | S1 | Polariscope cutaway orbit: 10% cyan `100,000 PSI` skin squeezing crimson tension core | `cutaway_open=615` |
| **B3** | `3B` | `751–900` | `12.5–15.0` | S1 | Slow-mo replay push-in: bullet crack deflects sideways along compressed surface | `bullet2_impact=810` |
| **B4** | `4A` | `901–1050` | `15.0–17.5` | S1 | Macro lateral slide down slender tail exposing naked crimson tensile fuse | `tail_zoom_start=910` |
| **B4** | `4B` | `1051–1200` | `17.5–20.0` | S1 | Steel Pliers clamp tail tip → SNAP! Micro-crack breaches core | `pliers_snap=1145`, `crack_wave_start=1150` |
| **B5** | `5A` | `1201–1350` | `20.0–22.5` | S1 | Mach-5 (`4,000 mph`) tracking ride racing beside bifurcating crack wavefront to head | `bgm_silence_start=1332` |
| **B5** | `5B` | `1351–1530` | `22.5–25.5` | S1 | Continuous pull-back CLIMAX: entire head detonates into Voronoi shards & powder cloud | `head_explode=1352`, `bgm_resume=1354` |
| **B6** | `6A` | `1531–1716` | `25.5–28.6` | S1 | Rising worm's-eye hero reveal: settled glass dust & fresh intact crystal drop | `powder_settle=1545` |
| **B6** | `6B` | `1717–1800` | `28.6–30.0` | S1 | Continuous C2 whip-pan loop back to exact Frame 1 (`loop_err < 1e-9`, silent tail) | `loop_whip_start=1717` |

---

## 5. Quality & Technical Locks
- **180° Axis & Framing:** `cam_y <= -0.22 m` everywhere; hero `NDC Y in [-0.24, +0.60]`; all 8 AABB corners inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= +0.72`; subtitles locked at `Y = 1470–1540 px` (`NDC Y = -0.560..-0.568`), sentence-case `DejaVuSans-Bold.ttf`, dropped `1.35s` early.
- **Optical Macro-DoF:** `f/5.6–f/8.0` across all macro shots (`0` soft-macro DoF warnings in `studio_framing_qa.run_contract_framing_qa`).
- **Diegetic Storytelling:** ZERO floating 3D text plaques; polariscope stress shown strictly through optical birefringence shaders, cutaway geometry, and Voronoi shatter physics.
