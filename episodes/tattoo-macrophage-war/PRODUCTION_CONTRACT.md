# PRODUCTION CONTRACT — `tattoo-macrophage-war` (V17.2 Native 4K)

**Title:** Your Skin Sheds Every 30 Days — So Why Is a Tattoo Permanent?
**Format:** Native 4K (`2160×3840`), 9:16 Vertical, `60 fps` (`1800` frames / `30.0s`), Cycles AgX 16-bit
**SSOT:** [`src/tmw_contract.py`](src/tmw_contract.py) | **Audio Version:** `v1` (`-14.0 LUFS`, `AAC 320k @ 48 kHz`)

---

## 1. Zero-Clone DNA
- **Lighting Mode:** **Mode B — Clinical Medical + Backlit Biological Macro**
  - 32-bit `.exr` HDRI IBL: Poly Haven `hospital_room_2` (2k `.exr`) via `cc0_assets.apply_hdri_world`.
  - **Stage 1 (Exterior Skin Macro, `X = 0 m`):** Clean soft clinical-teal studio backdrop (`LightPath.Is Camera Ray` gated) + `6000K` overhead softbox + powder-blue clinical fill (`p50 = 0.55–0.70, p05 >= 0.22`).
  - **Stage 2 (Microscopic Dermal Arena, `X = +40 m`):** Bright backlit translucent peach-rose dermal collagen cavern with warm subsurface glow, luminous cyan macrophage cytoplasm, and deep ruby-gold `1064 nm` picosecond laser highlight — zero dark or murky frames.
  - Compositor: `setup_agx_compositor(mode="cinema", vignette_factor=0.14, dispersion=0.0)` (CPU linear-light `Fog Glow`, zero chromatic aberration on macro tissue/optics).
- **Hero Money-Shot:** Picosecond `1064 nm` ruby-gold laser pulse piercing translucent skin harmlessly to shatter a giant obsidian ink boulder inside a translucent cyan macrophage via Voronoi fragmentation (`36+` shards + photoacoustic shock ring + `400 ms` digital BGM mute across `EV["bgm_silence_start"]=1326 .. EV["bgm_resume"]=1350`).
- **Narrative Angle:** In-medias-res `0–3s` shock hook (tattoo needle punching past the 30-day shedding epidermis) → `5–10s` epidermal flake-off vs permanent dermal pigment → `10–15s` immune macrophage engulfment & size-freeze re-hook → `15–20s` macrophage apoptosis & neighbor recapture relay → `20–25.5s` `1064 nm` picosecond laser shatter climax → `25.5–30.0s` lymphatic flush & exact `0.0` loop back to Frame 1.
- **Sonic Palette:** Hybrid CC0/PD WAV samples + 3-layer procedural Foley (`40–80 Hz` sub, `200 Hz–2 kHz` dermal/organic transients, `4–12 kHz` high-voltage laser & micro-shard shimmer): tattoo coil hum & rhythmic needle punches, cellular engulf squish, apoptotic membrane pop, high-voltage picosecond laser crack + sub-bass shatter, lymphatic flush, clinical room-tone bed, `400 ms` climax BGM mute, and 99-word `en-US-BrianNeural` narration ending at `28.55s` (`1.45s` silent visual loop).

---

## 2. Verified Science & Dimensional Scale (Baranska et al. 2018, *J. Exp. Med.*)
- **Epidermal Turnover (`~28–30 days`):** Keratinocytes migrate upward and shed continuously; surface ink flakes away during healing.
- **Dermal Pigment Depth (`1–2 mm`):** Tattoo needles deposit insoluble carbon/metal-oxide pigment aggregates (`0.5–5 µm`, far larger than phagolysosome breakdown limits) into the stable dermis.
- **Capture-Release-Recapture Cycle:** Dermal macrophages engulf pigment droplets, hold them for months/years, die by apoptosis, and release intact pigment that neighboring macrophages immediately recapture — keeping tattoos permanent despite cellular turnover.
- **Picosecond Laser Removal (`1064 nm` Nd:YAG):** Trillionth-of-a-second pulses pass through translucent epidermis and fracture pigment boulders photomechanically into `< 0.1 µm` sub-micron fragments that macrophages clear via lymphatic vessels.
- **Dual-Stage Scale (`+40 m` X-isolation):**
  - **Stage 1 (`100×` Skin Slab, `X = 0 m`):** `X ∈ [-0.26, +0.26]`, `Y ∈ [-0.14, +0.14]`, cutaway at `Y = -0.14`; Hypodermis `Z ∈ [-0.080, 0.000]`, Dermis `Z ∈ [0.000, 0.165]`, Epidermis `Z ∈ [0.165, 0.200]`; Needle `X = 0.0`, `Z = 0.242 -> 0.095`; Dermal ink `Z = 0.095`, Surface ink `Z = 0.201`.
  - **Stage 2 (`500×` Dermal Cavern, `X = +40 m`):** Hero ink boulder at `(40.0, 0.0, 0.115)` (`R = 0.034 m`); Macrophage `R = 0.050 m`; Skin roof `Z = 0.245 m`; Laser nozzle `(40.0, 0.0, 0.370)`; Lymphatic vessel `(40.06, 0.02, 0.075) -> (40.26, 0.02, 0.025)`.

---

## 3. Verified Real CC0 / Printables / Blendkit Assets (`ASSET_IDS`)
| Role | Source | Asset ID / Slug | Notes |
| :--- | :--- | :--- | :--- |
| Clinical HDRI IBL | Poly Haven | `hospital_room_2` (2k `.exr`) | Mode B clinical softbox reflections on steel & wet tissue |
| Micro-Pore Skin Base PBR | Poly Haven | `leather_red_02` (2k PBR) | Normal/roughness micro-pore skin shader base (`box_projection=True`) |
| Stainless Needle & Grip PBR | Poly Haven | `metal_plate` (2k PBR) | Brushed surgical stainless steel needles & cartridge accents |
| Tattoo Cartridge Grip | Printables (CAD `.stl`) | `488968` | Real adjustable tattoo machine cartridge grip on Stage 1 |
| Picosecond Laser Handpiece | Blendkit (Free `.blend`) | `86116550-5fbb-4891-b3a2-34323383250b` | Laser cutter nozzle mounted at `(40.0, 0.0, 0.370)` |

---

## 4. 6-Beat & 13-Subshot Master Breakdown (`1800f` @ `60 fps` = `30.0s`)
| Beat | Subshot | Frames | Time (s) | Stage | Visual Action & Camera Grammar | Key `EV` Milestones |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **B1** | `1A` | `1–78` | `0.0–1.3` | S1 | Macro Mute Test push-in: cartridge needle drives straight through epidermis pores | `needle_punch_start=1`, `needle_deep_peak=52` |
| **B1** | `1B` | `79–192` | `1.3–3.2` | S1 | Cutaway orbit: rapid needle oscillation depositing deep obsidian dermal ink plume | `ink_deposit_1=90` |
| **B1** | `1C` | `193–300` | `3.2–5.0` | S1 | Macro cutaway reveal: needle lifts clear, exposing epidermis/dermis/hypodermis layers | `cutaway_reveal=195` |
| **B2** | `2A` | `301–450` | `5.0–7.5` | S1 | Lateral surface glide: 30-day epidermal turnover curls & flakes surface ink away | `shed_wave_start=310`, `surface_ink_flake_off=430` |
| **B2** | `2B` | `451–600` | `7.5–10.0` | S1 | Cross-section orbit: clean new epidermis above untouched deep dermal pigment | `shed_complete=560` |
| **B3** | `3A` | `601–750` | `10.0–12.5` | S2 | `+40 m` dermal cavern orbit: cyan macrophage M1 glides in toward giant ink boulder | `m1_approach_start=610`, `m1_engulf_start=700` |
| **B3** | `3B` | `751–900` | `12.5–15.0` | S2 | Macro push-in: M1 wraps boulder completely and strains, frozen by oversized pigment | `m1_engulf_complete=785`, `m1_strain_peak=860` |
| **B4** | `4A` | `901–1050` | `15.0–17.5` | S2 | Cutaway orbit: M1 undergoes apoptosis, blebs & bursts open, releasing intact ink | `m1_apoptosis_start=945`, `m1_burst_release=1035` |
| **B4** | `4B` | `1051–1200` | `17.5–20.0` | S2 | Macro push-in: fresh neighbor M2 lunges from `+X` and recaptures boulder in relay | `m2_lunge_start=1055`, `m2_recapture_lock=1140` |
| **B5** | `5A` | `1201–1350` | `20.0–22.5` | S2 | Vertical tilt-down from laser nozzle through skin roof → `1064 nm` ruby-gold blast | `laser_charge_start=1220`, `bgm_silence_start=1326`, `laser_fire=1338`, `ink_shatter=1348`, `bgm_resume=1350` |
| **B5** | `5B` | `1351–1530` | `22.5–25.5` | S2 | Continuous pull-back CLIMAX: photoacoustic shock ring & `36+` Voronoi ink shards | (continuous from `5A`) |
| **B6** | `6A` | `1531–1716` | `25.5–28.6` | S2 | Tracking sweep: M2 hauls shattered ink dust down translucent lymphatic vessel | `lymph_sweep_start=1545`, `lymph_drain_peak=1650` |
| **B6** | `6B` | `1717–1800` | `28.6–30.0` | S1 | Hard cut to Stage 1 + C2 glide into exact Frame 1 (`loop_err == 0.0`, silent tail) | `loop_whip_start=1717` |

---

## 5. 99-Word Broadcast Narration (`VOICE_SEGMENTS`)
| Beat | Window (s) | Rate | Words | Narration Text |
| :--- | :--- | :--- | :---: | :--- |
| **B1** | `0.05–4.85` | `+4%` | 17 | Every thirty days your outer skin sheds away, yet a tattoo needle punches ink past that layer. |
| **B2** | `5.05–9.90` | `+4%` | 16 | Surface ink flakes off with dead epidermis, but deeper pigment lands inside your stable dermal tissue. |
| **B3** | `10.05–14.90` | `+4%` | 17 | Instantly, immune cells called macrophages swallow the ink, only to freeze because those particles are too huge. |
| **B4** | `15.05–19.90` | `+4%` | 18 | Even when that macrophage finally dies and bursts open, a fresh neighbor lunges in and swallows it again. |
| **B5** | `20.05–25.35` | `+5%` | 19 | Only a picosecond laser breaks that cycle, firing through translucent skin to shatter trapped ink boulders into tiny dust. |
| **B6** | `25.50–28.55` | `-2%` | 12 | Now macrophages flush the dust away, breaking the relay that outlasts how |

---

## 6. Quality & Technical Locks
- **180° Axis & Framing:** `cam_y <= -0.20 m` everywhere; hero `NDC Y ∈ [-0.24, +0.60]`; all 8 AABB corners inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= +0.72`; subtitles at `Y = 1470–1540 px` (`NDC Y = -0.560..-0.568`), sentence-case `DejaVuSans-Bold.ttf`, dropped `1.45s` early.
- **Optical Macro-DoF:** `f/6.3–f/8.0` across all macro shots (`0` soft-macro DoF warnings in `studio_framing_qa.run_contract_framing_qa`).
- **Diegetic Storytelling:** ZERO floating 3D text plaques; biology and laser photomechanics shown purely through laminar tissue cutaways, subsurface macrophage translucency, photoacoustic shockwaves, and Voronoi shard fragmentation.
