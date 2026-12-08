# PRODUCTION CONTRACT — `how-nuke-works` (V18 Native 4K)

- **Episode Slug:** `how-nuke-works`
- **Title:** How a Nuclear Bomb Works (Mid-Air Cutaway to Miniature Star)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2100` frames (`35.00 s`)
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` + GPU `OIDN`), 16-bit PNG intermediate frames, scene-referred `AgX - Punchy` linear compositor (`Fog Glow` halation, 6-blade bokeh, zero sclera/closeup CA).
- **SSOT:** `src/nuke_contract.py` (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — High-Altitude Sunlit Desert Air-Burst** (`kloppenheim_06_puresky` 32-bit `.exr` HDRI + crisp `0.9°` high-altitude sun + arid desert floor far below at `Z = -340m`), contrasted against incandescent internal detonation flashes, cyan implosion shockwaves, electric-violet speed-of-light X-ray waves, and a `100M°C` blue-white fusion star core.
2. **Hero Signature Money-Shot:** Continuous vertical mid-air nose-down drop (`9:16` native vertical stack) → time-freeze `120°` solid-walled cutaway peel → Stage-1 plutonium implosion & atomic chain reaction → **Beat-5 light-speed violet X-ray race** outrunning orange fission debris up the mirror-polished radiation channel to crush Stage-2 into a miniature fusion star → Beat-6 mid-air fireball & white Wilson condensation shockwave ring.
3. **Direct Script (Zack D. Films Law, `103 words`, `~2.94 wps`, ZERO meta-intros):**
   - `B1 (0.0–6.0s)`: *"When a nuclear bomb drops to detonation altitude, explosives around a hollow plutonium core fire inward all at once."*
   - `B2 (6.0–12.0s)`: *"This shockwave crushes the metal ball smaller, packing its atoms so tight that they hit critical mass."*
   - `B3 (12.0–19.0s)`: *"One neutron splits an atom in half, releasing more neutrons that split trillions more in a millionth of a second."*
   - `B4 (19.0–24.0s)`: *"That's an atomic bomb. But in a hydrogen bomb, that explosion is just the trigger."*
   - `B5 (24.0–31.0s)`: *"Its X-rays race ahead at light speed, crushing a second capsule of hydrogen until the atoms fuse into a miniature star."*
   - `B6 (31.0–35.0s)`: *"All of this finishes in one microsecond, before the shell even breaks."*
4. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; physics told via color-coded machined layers, solid beveled `12mm` cutaway walls, shockwave shells, atomic splits, and X-ray wavefronts. Channel branding `"GOYAL S MO TEST-01"` stenciled physically in 3D on the bomb's steel aft shroud (zero 2D overlay).
5. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `#FFFFFF` + `4 px` `#000000` outline, locked at `Y ≈ 1502 px` (`NDC Y = -0.562`).

---

## 2. Continuous 6-Beat Single-Scene Architecture (`1..2100` @ `60 fps`)

| Beat | Frames | Time (s) | Continuous Camera & Visual Mechanism | Key Event (`EV`) |
|---|---:|---:|---|---|
| `B1_DROP_DETONATE` | `1..360` | `0.00–6.00` | High-altitude vertical drop (`shutter=0.55`) → nose radar altimeter flash → time-freeze `120°` cutaway peel → all 20 explosive lenses ignite simultaneously | `altimeter_pulse=128`, `cutaway_open=148`, `explosives_fire=250` |
| `B2_IMPLOSION` | `361..720` | `6.00–12.00` | Tight Stage-1 orbit (`Z=-0.58m`); inward cyan spherical shockwave crushes tamper & hollow plutonium pit to half radius (`2×` density) → initiator pulse | `shockwave_start=365`, `critical_mass=685` |
| `B3_CHAIN_REACTION` | `721..1140` | `12.00–19.00` | Seamless local-space Fresnel X-ray dive inside compressed plutonium lattice; `1→3→9→27→81` neutron fission splits turn core blinding white-hot | `first_split=780`, `cascade_peak=1060` |
| `B4_TRIGGER_TWIST` | `1141..1440` | `19.00–24.00` | Vertical pullback framing BOTH blazing Stage 1 (bottom) and calm cylindrical Stage 2 (top) along the polished radiation channel | `stage2_reveal=1240` |
| `B5_XRAY_FUSION` | `1441..1860` | `24.00–31.00` | Tracking dolly rising with light-speed violet X-rays outrunning orange debris → radial Stage-2 crush → sapphire hydrogen atoms fuse into miniature star | `bgm_silence_start=1455`, `xray_race_start=1460`, `bgm_resume=1476`, `fusion_star_ignite=1715` |
| `B6_MICROSECOND_BLAST` | `1861..2100` | `31.00–35.00` | Rapid pullback outside casing; white-gold plasma pours through bolted seams → time unfreezes into mid-air fireball + white Wilson ring → clean loop to `f=1` | `shell_seam_glow=1890`, `shell_break_blast=1970` |

---

## 3. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **32-bit `.exr` HDRI:** `kloppenheim_06_puresky` (Poly Haven sunlit sky).
- **2K/4K Box-Projected PBR:** `metal_plate`, `rust_coarse_01`, `sandstone_cracks` (Poly Haven).
- **Custom Machined Hero Assembly:** Precision-modeled vertical two-stage thermonuclear cutaway (`3.50m` tall, `0.96m` diameter, bolted flanges, riveted tail fins, geodesic explosive lenses, nested fusion cylinder, embedded 3D atomic fission/fusion lattices).
