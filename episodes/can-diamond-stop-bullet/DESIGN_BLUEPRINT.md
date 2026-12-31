# S3-26 — Can a Diamond Stop a Bullet? (`can-diamond-stop-bullet`) — V7 Design Blueprint

- **Episode:** `S3-26` | **Slug:** `can-diamond-stop-bullet` | **Format:** `1080×1920` (4K60 target `2160×3840 @ 60 fps`), `22–24s` (`~1320–1440f`)
- **Playbook Standard:** `AGENTS.md` V23 — Zero-gap Bullet-Cam (`src/studio_bullet_cinema.py`), 100% physical crystal cleavage cutaway, `<= 1 mm` collinear Act-1 ray (`p20_v6_act1_ray.py` pattern), `src/studio_v7_headhole.py` 3D forehead bullet hole, Mixkit Pro BGM + `0.00000` noise floor.

---

## 1. Verified Crystal & Ballistic Physics (**Hardness Mohs 10 ≠ Toughness**)
- **Hardness vs. Fracture Toughness:** Diamond ranks **Mohs 10** (`~70–150 GPa` Vickers) solely because short, rigid `sp³` covalent C–C bonds (`1.54 Å`) resist slow scratching — with virtually zero room-temperature plastic ductility. Its fracture toughness is only **`K_Ic ≈ 3.4 MPa·m^(1/2)`** (vs. hardened steel **`45–100+ MPa·m^(1/2)`**, `12–25×` tougher) at low density (**`3.515 g/cm³`** vs. steel `7.85 g/cm³`).
- **Octahedral `{111}` Cleavage Failure:** Diamond possesses perfect 4-directional **octahedral `{111}` cleavage planes** (`70.53° / 109.47°` interplanar angles) where C–C bond density is lowest.
- **9×19mm FMJ Impact Chain:** A `115 gr` (`7.45 g`) 9mm FMJ at `360 m/s` (`480 J`, `2.68 kg·m/s`, `~15–20 GPa` peak contact shock) drives an `~18,000 m/s` shockwave across the lattice, snapping `{111}` planes in microseconds. Even a massive **50 mm-wide museum brilliant diamond** (`~450 ct`, `31 mm` crown-to-culet) does **not** ricochet or stop the slug — it explodes into glittering crystal dust & sharp shards while the 9mm punches straight through into the hero!

---

## 2. Luxury Dark-Velvet Jewel Museum Vault Set & Lighting (Mode D)
- **IBL World:** `cc0_assets.apply_hdri_world("studio_small_09", res="4k")` (`studio_small_09_4k.exr`, dark exposure `0.35`, camera-ray gated to obsidian vault shell for razor-sharp gem fire & gunmetal reflections).
- **Signature Museum Contrast Lighting:**
  - **Display Hero Spot:** Narrow **`28°` `3000K`** museum ceiling spotlight focused dead-center on the black-velvet plinth & diamonds (warm gold rim sparkle on brass bezel & table facets).
  - **Security Rim & Constant Glock Rig:** Cool **`6800K`** security vault rim (`AREA`, `visible_glossy=False` on wide fills so black polymer stays deep `lin 0.012`) + constant hero Glock key/rim & glossy `SpecStrip` (gun stays cleanly lit after muzzle flash dies) + 3 light-linked bullet specular rims.
- **Hero Plinth & Bokeh Background:**
  - **Black Velvet Plinth:** Matte plush black velvet (`lin (0.008, 0.008, 0.011)`, `Rough 0.90`, `Sheen 0.65`, micro-nap normal bump) with **machined brushed-brass bezel** (`Metallic 0.96, Rough 0.22, Aniso 0.55`, `1.5 mm` 3-seg bevel) cradling Massive Diamond #2 + front brass 4-prong solitaire mount for Diamond #1.
  - **Moody Bokeh BG:** Deep crimson **velvet rope stanchions** with turned brass posts, dark veined marble vault piers (`2K` PBR box-projected), and subtly backlit **glass museum display cases** (`TIR-proof Transparent + Fresnel`) softly blurred at `f/1.8–2.2`.

---

## 3. Blender 5.3 Dispersive Diamond Shader & 100% Physical Cleavage Cutaway
- **Native Blender 5.3 Dispersive Diamond Material (`Mat_Hero_Diamond`):**
  - `Principled BSDF`: **`IOR = 2.417`**, **`Dispersion = 0.044`** (physical diamond Abbe fire), **`Roughness = 0.005`**, `Transmission Weight = 1.0`, `Coat Weight = 0.20`, `Coat Roughness = 0.002`, crisp faceted `57-facet` Round Brilliant geometry (`0.15 mm` micro-bevel on facet edges for specular glint).
  - **Shadow Bypass Law:** `Mix Shader(Fac = LightPath.Is Shadow Ray)` → `Transparent BSDF(0.98, 0.99, 1.00)` to prevent black crystal shadow extinction and let `3000K` caustic light punch onto the black velvet.
  - **Cycles Bounces:** `transparent_max_bounces = 24`, `transmission_bounces = 14`, `glossy_bounces = 8`, `max_bounces = 16`, `sample_clamp_indirect = 8.0`.
- **100% Physical Slow-Mo Crystal Cleavage Cutaway (Zero Blurry X-Ray Shells):**
  - Solid beveled **CNC-clean half-section physical cutaway** of the 50 mm diamond matching exterior dispersion 1:1.
  - **Internal `{111}` Fault Planes:** Intersecting `70.53°` octahedral cleavage sheets radiating from the copper bullet entry apex (`local-space` animated radial crack mask, crisp Fresnel white-cyan spectral edge glow) → escalating directly into **baked `shatter_mesh_voronoi` prism shards** (`48+` angular crystal chunks) + **glittering prism dust cloud** (`LayerWeight`-driven micro-sparkle particles, zero opaque smoke boulders).
  - **Calibrated Macro Cavity Lights:** Strictly **`1.8W` cavity key** (`3400K`) + **`1.6W` cleavage rim** (`6800K`) — zero `+4 EV` overexposure wash!

---

## 4. Hero Cast, Default Gun & Exact Collinear Act-1 Coordinates
- **Hero Gun:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` ZEV/TTI Glock 9mm via `asset_bank.load_goyal_glock()`, `GLOCK_ROOT_ROT_Z_DEG = +90.0°` firing `+Y`) + 144-seg 3-groove ribbed golden-copper FMJ (`1.38×` open flight, `1.00×` cutaway).
- **Hero Actor:** `assets/goyal_hero_master.blend` configured with `studio_v5_character.apply_v5_character_master(..., archetype="clean_shaven_espresso")` (**`clean_espresso`** — clean-shaven, espresso hair, jet-black velvet pupil bypass + 10:30 eyes-only `95W` catchlight) wearing a **tailored charcoal jacket** (matte wool twill `lin (0.020, 0.022, 0.026)`, `Rough 0.84`, `Sheen 0.48`, `show_p=False`, `CorrectiveSmooth + SOLIDIFY`, hybrid collar clearance).
- **Exact Collinear Act-1 Ray (`<= 0.1 mm` Error — `Z(y) = 1.520 + 0.100 * y`, Pitch `+5.711°`):**

| Element | World Center `(X, Y, Z)` m | Physical Spec & Alignment Note |
| :--- | :---: | :--- |
| **Glock Muzzle (`P_muzzle`)** | `(0.000, -1.250, 1.395)` | Pitched `+5.711°` around Ransom-Rest hinge (`p20_v6_act1_ray.py` solver) |
| **Diamond #1 (Solitaire)** | `(0.000, +0.100, 1.530)` | `Ø12 mm` (`~6 ct`) brilliant on front brass prong (`Z_step = 1.480 m`) |
| **Massive Diamond #2** | `(0.000, +0.450, 1.565)` | `Ø50 × 31 mm` (`~450 ct`) museum gem in black-velvet + brass bezel (`Z_top = 1.500 m`) |
| **Hero Forehead (`P_fh`)** | `(0.000, +0.950, 1.615)` | Standing at `HERO_BASE_POS = (0.000, +1.050, 0.000)`, facing `-Y`, `eyes Z=1.580 m` |

- **Continuous Trajectory:** Bullet blasts clean through **Diamond #1** (`Y=+0.100`) AND **Massive Diamond #2** (`Y=+0.450`) along ONE unbent ray straight into `P_fh` (`Y=+0.950`) — zero cut-smear jump, zero vertical mismatch!

---

## 5. V7 3D Forehead Bullet-Hole Shock Climax & Continuous Single-Set Beat Arc
- **5-Act Single-World Rhythm (`0.00–0.48s` speech-free `0 ms` gunfire):**
  1. **Act 1 — Live Fire & Double-Diamond Shatter (`0.0–5.0s`):** `f=1..12` Glock fire + recoil kick + spinning brass → `f=12..22` `10f` whip-blend → locked rear-3/4 Bullet-Cam (`NDC X ≈ -0.22`) watching the 9mm vaporize **Diamond #1** into crystal glitter and slam straight into **Massive Diamond #2** (`f/1.8` bokeh vault).
  2. **Act 2 — Banked Rewind & Mohs-10 Myth Setup (`5.0–9.0s`):** `-4.5°` banked rewind pulling crystal shards back into the 50 mm centerpiece; brief hero smug confidence behind the priceless museum plinth (*"Hardest material on Earth..."*).
  3. **Act 3 — 100% Physical `{111}` Cleavage Cutaway (`9.0–15.5s`):** Solid beveled half-section macro (`1.8W/1.6W` cavity lights) shows Mohs-10 hardness resisting scratching yet snapping along `70.53°` `{111}` cleavage fault planes (`K_Ic = 3.4 MPa·m^½`) at `18,000 m/s`.
  4. **Act 4 — Violent Voronoi Prism Detonation (`15.5–19.0s`):** Cutaway seals into full dispersive detonation — `48+` Voronoi prism shards + blinding rainbow crystal dust cloud explode outward as the barely-slowed 9mm exits the culet (`300 ms` exact `0.00000` digital silence at exit/impact peak).
  5. **Act 5 — Dead-Center V7 3D Forehead Bullet-Hole Climax (`19.0–23.0s`):** Zero filler direct-cut via `src/studio_v7_headhole.py`: rigid `head`-bone-locked `V7_HeadHole_Axis` (`0.000 mm` slip) + 64-seg `V7_HeadHole_Tube` + noise-feathered see-through forehead cutout + **centered straight-back recoil** (no right/left edge clip) + adaptive **`38..68 mm` raycast-clamped close-up** (`motion_blur_position='START'`) + `18W` flash (zero face whiteout) + glittering diamond dust + curling smoke, with brass bezel & shattered gem dust visible below (`<= 1.2s` hold, subs drop `1.0s` early).

---

## 6. Audio, Subtitles & QA Lock Gates
- **Audio (`-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `VO >= +6 dB`):** `en-US-BrianNeural` VO, Mixkit commercial Pro BGM (`src/studio_pro_bgm.py`, distinct vault-heist tension track, `0.00000` silence floor, exact `300 ms` climax silence), 100% real CC0 Foley (`0` synth: 9mm crack, high-frequency crystal/glass chime-shatter layers, brass bounce, sub-drop).
- **Subtitles & QA:** `1080×1920` sentence-case `subtitles.ass` (`Y=1510 px`, 1–4 words/line) + `verify_framing.py` (`100% PASS`) + `<1s` local ray/contact/pupil/light probe + 100%-frame 5s chunk QA (`qa_full_video_5s.py`) before 4K60.
