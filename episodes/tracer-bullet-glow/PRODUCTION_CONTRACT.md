# PRODUCTION CONTRACT — `tracer-bullet-glow` (V19 Native 4K)

- **Episode Slug:** `tracer-bullet-glow`
- **Title:** How a Tracer Bullet Glows Like a Laser at Night
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v4_tracer_hook`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.6–10.0`, `use_motion_blur = True`).
- **SSOT:** [`src/tracer_contract.py`](src/tracer_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode D — Nocturnal Tactical Firing Range** (`courtyard_night_4k.exr` 32-bit HDRI over deep midnight-navy sky `sRGB 6,10,22`, cool `6500K` moonlight rim vs blinding incandescent `2,000 °C` **crimson-magenta strontium flare `(1.0, 0.08, 0.04)` + white-hot core** illuminating the fluted steel muzzle, stacked olive-drab burlap sandbags & distant range berm silhouettes).
2. **Hero Signature Money-Shot:** Opens immediately (`f=1..135`) on an **explosive 3/4 wide nocturnal rifle shot over stacked olive-drab burlap sandbags** as a blazing crimson-red tracer bullet streaks right out of the glowing muzzle brake across the moonlit midnight sky (ruby laser flame ribbon, 52 spiraling molten sparks, vivid crimson sandbag bounce light, and 2 distant crimson tracer arcs over the mountain ridge), then sweeps seamlessly (`f=136..240`) into the precision CNC half-cutaway **M17 Red Tracer `.50 BMG` breech** (`GOYAL S MO TRACER` razor-sharp, 165 black smokeless gunpowder granules, glowing highlighted hollow chemical-flare tail) -> fluted-barrel chase -> ultra-slow-mo rear-3/4 strontium eruption -> wide 3-arc nocturnal laser finale.
3. **Direct Word-1 Mechanism Script (`48 words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.08–3.85 s`):** *"A tracer bullet rips through midnight air like a blazing red laser."*
   - **B2 (`4.00–7.95 s`):** *"Exploding gunpowder ignites a tiny chemical fuse packed inside the hollow base."*
   - **B3 (`8.10–12.15 s`):** *"Fifty meters out, strontium and magnesium erupt into a blazing crimson flame."*
   - **B4 (`12.55–15.65 s`):** *"Spinning at supersonic speed, it paints a red laser to steer aim."*
4. **Orchestral & Real-Foley Sonic Palette:** Suspenseful nocturnal strings, low brass & taiko pulse (`FluidSynth` orchestral score) + opening `.50 BMG` rifle crack & blazing red tracer streak zip at `0.15s`, crisp steel breech bolt-lock (`2.87s`), heavy `.50 BMG` chamber ignition boom, high-pressure hiss, muzzle brake crack, white-hot pyrotechnic whoosh & spark crackle, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, and supersonic nocturnal Doppler flyby streaks.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D plaques, ZERO 2D watermark. Mechanics explained purely through the opening crimson streak, diegetic hollow-tail highlight pulse, amber sub-igniter glow, white-to-crimson strontium plume, and corkscrew spark vortex. Official **`"GOYAL S MO TRACER"`** / **`"GOYAL S MO .50 TRACER"`** machined onto receiver (`X = -0.146 m`) and anodized muzzle brake `-Y` flat (`X = +0.570 m`).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique Nocturnal One-Take Camera & Pyrotechnic Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TAIL_REVEAL` | `1..240` | `0.00–4.00` | **1A (`1..135`)**: Wide 3/4 nocturnal rifle over stacked olive-drab burlap sandbags (`27→31 mm, f/6.3→7.6`): blazing crimson tracer rips out of glowing muzzle brake with ruby laser ribbon, 52 molten sparks & 2 distant ridge tracer arcs. **1B (`136..240`)**: Seamless dive into CNC cutaway `.50 BMG` breech (`40 mm, f/10.0`), bolt locks next live round (`f=172`), revealing 165 gunpowder granules & glowing highlighted hollow flare tail | `opening_shot=9`, `chamber_lock=172` |
| `B2_IGNITER_LAUNCH` | `241..480` | `4.02–8.00` | Under-slung fluted-barrel chase (`40→38 mm, f/10.0→9.5`): gunpowder explodes (`f=256`), scorching gas lights rear sub-igniter (`f=296`), bullet spins (`1:15"` twist) down barrel (`f=335`) & exits muzzle brake (`f=472`) | `powder_ignite=256`, `sub_igniter_lit=296`, `barrel_travel=335`, `muzzle_exit=472` |
| `B3_STRONTIUM_ERUPT` | `481..740` | `8.02–12.33` | **Signature Rear-3/4 Tail-Jet Wrap (`35→32 mm, f/9.0→7.1`)**: ultra-slow-mo right outside muzzle; delay burns through (`f=528`) & **ERUPTS** into `2,000 °C` white-to-crimson strontium jet + corkscrew sparks (`f=548`) | `delay_burn_end=528`, `strontium_eruption=548`, `bgm_silence_start=735` |
| `B4_LASER_NIGHT_ARC` | `741..960` | `12.35–16.00` | **Nocturnal Crane Pull-Back (`32→28 mm, f/7.1→5.6`)**: `333 ms` silence (`735..755`), cutaway seals (`732..770`), supersonic hero + 2 companion rounds paint razor-sharp red laser arcs across dark sky | `bgm_resume=755`, `laser_streak_peak=815`, `night_arc_finale=910` |

---

## 3. Canonical World Coordinates, M17 Cutaway Spec & Verified Assets
- **Axis & Alignment:** Bore & flight along `+X` (`Y = 0, Z = 0`); cutaway faces `-Y` (`cam_y < 0` 180° axis lock). Breech `X = -0.225..-0.070 m`, brass casing base `X = -0.195 m` (`99.1 mm`), bullet seated `X = -0.115 m`, fluted barrel `X = -0.070..+0.520 m` (`8` flutes, `8` lands, `1:15"` twist = `16.49 rad/m`), anodized muzzle brake `X = +0.520..+0.620 m`, slow-mo flight `+0.620..+1.720 m`, finale `+5.200 m`.
- **M17 Red Tracer Cutaway (`58.7 mm`, `r = 6.5 mm`, `64`-seg copper jacket):** Base disc `u = 0.0..1.2 mm` (orifice `r = 2.0 mm`) → Stage-1 Sub-Igniter `1.2..9.2 mm` → Stage-2 Strontium Nitrate + Mg Flare `9.2..32.0 mm` (`r = 4.8 mm`) → Front Core `32.0..52.5 mm` → Crimson Tip `44.5..58.7 mm`.
- **Verified Assets (`src/cc0_assets.py`):** Blendkit `.50 BMG` Cartridge (`833be23b-62ea-4ebb-8659-e3a642166907`, native Z `0.1378 m`), Poly Haven 4K `courtyard_night_4k.exr` HDRI, 2K PBR `hessian_230`, `metal_plate`, `wood_plank_wall` & `aerial_rocks_04`.
- **QA Hero Frames (`8`):** `(28, 185, 296, 468, 562, 665, 815, 920)`.
