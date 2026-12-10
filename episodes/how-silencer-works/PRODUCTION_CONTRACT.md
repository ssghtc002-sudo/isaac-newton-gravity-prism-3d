# PRODUCTION CONTRACT — `how-silencer-works` (V18 Native 4K)

- **Episode Slug:** `how-silencer-works`
- **Title:** How a Gun Silencer Actually Works (Cobalt X-Ray Baffle Cutaway & Supersonic Twist)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1800` frames (`30.00 s`)
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU on Modal / CPU locally), 16-bit PNG intermediate frames, scene-referred `AgX - Punchy` linear compositor (`Fog Glow` halation, 6-blade bokeh, zero closeup CA).
- **SSOT:** `src/silencer_contract.py` (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Bright Daylight Sky Studio** (`kloppenheim_06_puresky` 32-bit `.exr` HDRI driving hyper-real steel, cobalt-glass & mirror-gold brass reflections, decoupled via `LightPath.Is Camera Ray` to a clean azure-to-horizon sky gradient `#66a0f0 -> #c8e0f8`), paired with sharp 3-point specular rim/key lights (`p50 ≈ 0.45–0.65`, zero dark mud).
2. **Hero Signature Money-Shot:** Real multi-part high-poly tactical pistol (`Blendkit Glock`, 22 separated mechanical shells) standing upright along `+X` bore axis (`Muzzle X=0.0, Y=0.0, Z=0.0`) with **selective `@zackdfilms` cobalt-blue refractive X-ray glass** on ONLY the Slide & Suppressor Outer Sleeve while the lower gunmetal frame, grip, trigger, barrel, and internal 7-stage cone baffles stay crisp solid metal — tracking incandescent orange-gold gas stripping into the baffles and cooling into cyan vortexes, followed by the supersonic **Mach shock-cone** twist and subsonic slide-clack payoff!
3. **Direct Script (Zack D. Films Law, `88 words`, `~2.93 wps`, ZERO meta-intros):**
   - `B1 (0.0–4.4s)`: *"When a bullet leaves a barrel, superheated gas explodes out right behind it."*
   - `B2 (4.4–8.2s)`: *"That sudden pressure spike slams the air, creating a deafening shockwave."*
   - `B3 (8.2–12.8s)`: *"Attach a silencer, and the bullet still flies straight through the open center."*
   - `B4 (12.8–19.8s)`: *"But the trailing gas gets trapped inside angled metal baffles. It swirls, cools down, and loses pressure before slowly bleeding out."*
   - `B5 (19.8–24.8s)`: *"Still, movies lie—a fast bullet breaks the sound barrier, snapping with a sonic boom."*
   - `B6 (24.8–30.0s)`: *"Switch to slower subsonic ammo, and the loudest sound left is the metal slide clacking."*
4. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; physics shown via cobalt X-ray glass over solid steel, 7 precision cone baffles, color-shifting orange→cyan gas vortexes, translucent shockwave rings, and a Mach shock-cone. Channel branding `"GOYAL S MO CUSTOM"` / `"GSM 9011"` physically engraved in 3D on the pistol frame above the trigger guard and on the titanium suppressor collar (zero 2D overlay).
5. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `#FFFFFF` + `4 px` `#000000` outline, locked at `Y ≈ 1502 px` (`NDC Y = -0.562`).

---

## 2. Continuous 6-Beat Single-Scene Architecture (`1..1800` @ `60 fps`)

| Beat | Frames | Time (s) | Continuous Camera & Visual Action | Key Event (`EV`) |
|---|---:|---:|---|---|
| `1A_hook_rear34` | `1..132` | `0.00–2.20` | Rear-3/4 hero angle (`68mm`): cobalt-glass slide reveals chambered 9mm round igniting; trigger pulls (`f=25`), bullet races down barrel trailed by golden combustion gas | `shot1_trigger=25`, `shot1_ignite=45` |
| `1B_side_eject` | `133..264` | `2.20–4.40` | Tight side-macro (`85mm`) right on ejection port & `"GOYAL S MO"` frame engraving: slide kicks back, mirror-gold brass casing ejects spinning up-right as fiery muzzle jet erupts at `X=0.0` | `shot1_muzzle_exit=155`, `shot1_casing_eject=162` |
| `2_shockwave_blast` | `265..492` | `4.40–8.20` | Hero 3/4 pullback (`42mm`): explosive 165 dB translucent concentric shockwave rings blast radially off bare muzzle `X=0.0` | `shockwave_peak=310` |
| `3_silencer_attach` | `493..768` | `8.20–12.80` | Smooth crane side-3/4 (`62mm`): titanium suppressor threads cleanly onto `X=0.0..0.205`, sleeve shifts to cobalt X-ray glass revealing 7 angled baffles; Shot #2 bullet zips dead-center through bore | `suppressor_lock=565`, `shot2_fire=615`, `shot2_enter_tube=660` |
| `4_baffle_vortex` | `769..1188` | `12.80–19.80` | **Money-Shot Macro Track (`95mm`)** riding alongside the suppressor cutaway: incandescent orange gas strips into chambers 1→7, swirling & cooling to glowing cyan vortexes while only a tiny soft wisp bleeds out `X=0.205` | `baffle_fill_start=775`, `baffle_cool_peak=1010`, `wisp_exit=1120` |
| `5_supersonic_twist` | `1189..1488` | `19.80–24.80` | Hard cut to downrange tracking shot (`72mm`) riding beside pointed supersonic bullet (`X=0.35..1.45`): razor-sharp translucent **Mach shock-cone** snaps off its nose with crisp sonic ripple | `bgm_silence_start=1248`, `sonic_boom_crack=1266`, `bgm_resume=1268` |
| `6_subsonic_clack` | `1489..1800` | `24.80–30.00` | Cut back to tight pistol slide & muzzle macro (`75mm`): heavy flat-nose subsonic bullet exits silently (zero Mach cone, tiny puff) while steel slide cycles sharply back and clacks forward cleanly | `shot3_subsonic_fire=1560`, `slide_clack_shut=1655` |

---

## 3. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **Hero Pistol (`.blend`):** Blendkit `57046a86-0d6b-4253-a105-462afcfe3c26` (*Glock*, 14,835 verts, 22 cleanly separable mechanical shells: Frame, Slide, Barrel, Trigger, Sights, Extractor, Recoil Rod, Magazine, Pins).
- **Hero Ammo (`.blend`):** Blendkit `4f000bdf-e84f-4f94-a880-c105f9ad4560` (*9mm Parabellum*, 4 separate meshes: `bullet`, `Casing`, `primer`, `powder`).
- **32-bit `.exr` HDRI:** `kloppenheim_06_puresky` (`2k`, Poly Haven sunlit sky).
- **2K Box-Projected PBR:** `metal_plate` (`2k`, Poly Haven gunmetal micro-detail).
- **Custom Precision Cutaway:** 7-baffle machined titanium suppressor (`X=0.000..0.205m`, OD `36mm`, `11.5mm` central bore) + cobalt-blue refractive outer sleeve + 3D engraved `"GOYAL S MO"` markings + custom ballistic/vortex/Mach-cone VFX.
