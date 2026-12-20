# PRODUCTION CONTRACT — S3-03 `can-katana-cut-bullet-in-half`

## 1. Zero-Clone Visual DNA & Lighting Mode
- **Episode Slug**: `can-katana-cut-bullet-in-half` (`S3-03`)
- **Builder**: `episodes/can-katana-cut-bullet-in-half/src/build_katana_scene.py`
- **Resolution / Timing**: `1080×1920` (FHD QA) / `2160×3840` (4K60), `60 fps`, `1236` frames (`20.60 s`)
- **Lighting Mode D — Moody Japanese Ballistic Dojo Bay**:
  - **Environment**: Dark charred Shou-Sugi-Ban vertical cedar slats with real recessed shadow gaps + twin warm glowing `2700K` Shoji lantern screens with cedar `kumiko` lattice framing + dark oiled walnut/cedar ballistic bench.
  - **IBL**: Real 4K `studio_small_09.exr` HDRI (`strength=0.68`, camera-ray gated to deep nocturnal dojo shadow) casting crisp specular reflections across the curved blade and wavy crystalline `hamon`.
  - **Key vs Rim**: Crisp cool `6200K` steel-edge key light raking across the `shinogi-zukuri` diamond bevel vs warm `2700K` Shoji lantern rim pools.
  - **Light Reflection Hygiene**: ALL `AREA`/`POINT` lights strictly `visible_camera=False, visible_glossy=False, visible_transmission=False` (zero specular mirror bars on polished steel).
- **Hero Money-Shot**: Symmetrical high-speed **CLEAN SPLIT** — the 9mm copper FMJ bullet parts right down the center on the razor `ha` edge into **two mirrored half-bullets** (outer curved copper jacket + gleaming freshly-sliced flat metallic silver-grey lead inner cross-section face) curling outward past both sides of the unharmed katana with molten amber-gold spark streaks and shaved lead ribbons.
- **In-World 3D Branding**: `GOYAL S MO` laser-etched neutral brushed silver (`Emission=0`) on the front machined dark-steel vise baseplate, 100% unclipped inside `|NDC X| <= 0.82` and clear above subtitles.
- **Orchestral / Sonic Palette**: FluidSynth (`FluidR3_GM.sf2`) Japanese Koto, Shakuhachi, Shamisen, Taiko, Contrabass & Tremolo Strings in D Hirajoshi / D minor with exact `300 ms` digital silence (`peak=0.00000`) right before the split climax, layered with 100% real CC0 WAV Foley (`0` synth violations).

## 2. Verified Metallurgy & Ballistic Physics
- **9×19mm Parabellum FMJ**: Soft lead core (~5–10 HB Brinell hardness) wrapped in a thin (~0.5 mm) malleable gilding-metal copper jacket, traveling ~350–370 m/s (~1,150–1,220 fps) with right-hand rifling spin.
- **Differential-Quenched Katana (`Tamahagane`)**: Clay-tempered (`tsuchioki`) folded high-carbon steel with a **hardened martensitic cutting edge (`ha`, ~60–62 HRC)** bounded by the visible wavy crystalline **`hamon`** temper line, backed by a tougher, slightly softer spine (`mune`, ~40–45 HRC) that absorbs shock without snapping.
- **Split Mechanics**: Because the katana edge is vastly harder than lead and copper and meets the projectile straight along its wedge axis, the blade acts like a rigid splitting wedge — shearing the soft bullet cleanly down its centerline into two symmetrical halves that diverge outward past both blade flats while the steel edge survives intact.

## 3. Exact Locked Verbatim Voiceover Script (`en-US-BrianNeural`, `rate=+0%`)
> "A 9mm bullet flies straight toward the razor edge of a katana. It looks like the bullet should snap the thin blade clean in two. Instead, the opposite happens. The bullet is soft lead, while the katana's edge is hardened folded steel. The blade slices straight down the center, splitting the bullet cleanly into two halves that fly past on both sides."

| Segment ID | Start (s) | Max End (s) | Verbatim Text |
|---|---:|---:|---|
| `s1a_bullet_approach` | `0.08` | `3.86` | A 9mm bullet flies straight toward the razor edge of a katana. |
| `s1b_snap_illusion` | `3.96` | `7.20` | It looks like the bullet should snap the thin blade clean in two. |
| `s1c_opposite` | `7.30` | `9.02` | Instead, the opposite happens. |
| `s2_soft_vs_steel` | `9.14` | `13.02` | The bullet is soft lead, while the katana's edge is hardened folded steel. |
| *(Digital Silence)* | `13.00` | `13.30` | Exact `300 ms` BGM digital silence (`f=780..798`, `peak=0.00000`) |
| `s3_clean_split` | `13.32` | `19.48` | The blade slices straight down the center, splitting the bullet cleanly into two halves that fly past on both sides. |

## 4. Continuous-World Shot Sheet (`1236` frames @ `60 fps`)
| Subshot | Frames | Time (s) | Lens / f-stop | Camera & Visual Action |
|---|---|---|---|---|
| `1A_macro_mute_test` | `1–84` | `0.00–1.40` | `85→82 mm` `f/4.2` | Ultra-tight macro tracking spinning 9mm copper FMJ bullet (`bullet` sub-mesh, oxidized lead base, Fresnel Mach wake) racing toward gleaming katana edge. |
| `1B_front34_vise_katana` | `85–246` | `1.42–4.10` | `48→52 mm` `f/4.0` | Hard cut (`f=84`) to front-3/4 silhouette: curved katana + `habaki` + `tsuba` + `tsuka` clamped in `GOYAL S MO` vise on walnut bench, Shoji bokeh behind. |
| `1C_tension_blade_kiss` | `247–536` | `4.12–8.93` | `52→74 mm` `f/3.8` | Continuous orbital push-in toward razor `ha` edge as bullet slows into ultra-slow-mo kiss (`f=472`) — tension peaks as it looks ready to snap the thin blade. |
| `2_macro_material_contrast` | `537–792` | `8.95–13.20` | `80→88 mm` `f/5.0` | Hard cut (`f=536`) to in-place contact cutaway: warm amber Fresnel rim on soft lead core (`f=555..655`) vs icy-blue Fresnel rim along hardened `hamon` edge (`f=655..778`), ending in `300 ms` silence (`f=780..798`). |
| `3A_clean_split_climax` | `793–984` | `13.22–16.40` | `64→52 mm` `f/4.2` | Hard cut (`f=792`) to elevated 3/4 split angle: blade slices straight down center (`f=800`), swapping cleanly into two mirrored half-bullets with gleaming freshly-sliced silver-grey lead faces + molten amber-gold sparks & lead ribbons. |
| `3B_halves_fly_past_payoff` | `985–1236` | `16.42–20.60` | `52→45 mm` `f/4.4` | Continuous sweeping pullback showcasing both diverging halves curling past both sides of the pristine unharmed katana, finishing with `1.20 s` silent visual payoff. |

## 5. Real Assets & PBR Manifest
- **Real GLBs (`assets/`)**: `bullet_9mm_parabellum.glb` (`"bullet"` sub-mesh ONLY), `machinist_bench_vise.glb`
- **4K HDRI**: `studio_small_09` (`4k`)
- **2K PBR Maps**: `Metal009` (katana steel / vise), `Metal046B` (hammered iron `tsuba`), `Metal048B` (copper FMJ jacket), `Metal047A` (brass `habaki`), `Fabric026` (silk `tsuka-ito`), `wood_planks_grey` (charred cedar slats), `wood_table_001` / `Wood051` (walnut/cedar bench)

## 6. Hard Gates Checklist (Gates 1–4)
- [ ] All `.py` / `.md` files `<= 350` lines
- [ ] `python3 -m compileall -q src audio`
- [ ] `audit_animation_scene.py` (`0 FAIL`)
- [ ] `verify_framing.py` (`100% PASSED`)
- [ ] Audio: `audit_sfx_script()` (`0` synth violations), `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `vo_sfx_snr_db >= +6.5 dB`, exact `0.00000` 300ms silence
- [ ] Live `0.25s` `ffmpeg` subtitle burn-in dry-run (`subtitles.ass` + `subtitles/fonts/` + `master_audio.wav`)
- [ ] Blender 5.3 `--dry-run` (`ray_occlusions=0`)
