# PRODUCTION CONTRACT — `how-smoke-grenade-works` (S2-29, V19 Native 4K)

- **Episode Slug:** `how-smoke-grenade-works`
- **Title:** How a Smoke Grenade Works
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1545` frames (`25.75 s`, `618` exact frames @ `24 fps`)
- **Audio Version:** `v1_smoke_grenade_25p75s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/smoke_contract.py`](src/smoke_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Tactical Concrete Proving Yard** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI sky + crisp `0.8°` afternoon sun casting razor-sharp shadows across worn concrete expansion joints, weathered Jersey barriers, sandbags, and distant arid proving ground perimeter). All cutaway, sublimation, vent-jet, and condensation beats occur **in-place inside the exact same sunlit 3D proving yard** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **U.S. AN-M18 Colored Smoke Grenade (`146 mm` tall, `64 mm` OD olive-drab sheet-metal canister with bright green top band & matte physical stencil `"M18 // GOYAL S MO"`, `Emission = 0.0`)** proving it NEVER explodes — instead unleashing a blinding wall of microscopic emerald-green solid dye dust:
   - **Beat 1 — Pin Pull, Spoon Ping & Spring Striker Fuse (`1..395`):** Tight sunlit macro (`85mm f/2.0`) — gloved thumb yanks the steel pull ring (`f=4`), curved safety lever ("spoon") springs free and pings across concrete (`f=58`) while the canister settles intact with ZERO blast (`f=108`); camera moves onto the top M201A1 fuze (`90mm f/1.8`) as the spring striker snaps `150°` (`f=231`), sparking (`f=255`) a slow, cool pyrotechnic delay fuse column burning downward into the starter cup.
   - **Beat 2 — Cool `485°C` Chemical Burn & Dye Sublimation Cutaway (`396..855`):** Solid CNC sheet-metal cutaway (`1.8 mm` machined wall bevel) slices cleanly open (`f=400`), exposing the `326 g` pressed cake of **potassium chlorate (`KClO3`) oxidizer, lactose sugar cool fuel, sodium bicarbonate coolant, and solid emerald-green organic dye**; a controlled low-temperature ember wave (`~485°C`, `f=479`) moves gently downward, cleanly **sublimating solid dye directly into shimmering pressurized hot gas (`f=688`) without charring black**.
   - **Beat 3 — Pressurized 4-Port Top Vents & Cool-Air Dye Dust Condensation (`856..1265`):** Tight macro above the canister's 4 circular top emission ports (`82mm f/2.0`) — **exact `300 ms` (`18f`) `0.00000` digital BGM silence (`f=894..912`, `14.900..15.200 s`)** -> pressurized emerald vapor blasts violently upward through all four top vents (`f=912`, `"shoots"`); extreme optical macro (`94mm f/1.8`) glides into the plume boundary where hot transparent vapor slams into `20°C` cool air (`f=1058`) and snaps instantaneously (`f=1118`) into **billions of microscopic (`1.5 µm`) solid colored dye dust specks**; CNC cutaway closes and seals `100%` cleanly (`f=1264`) before exterior crane pull-back!
   - **Beat 4 — Blinding Wall of Colored Dust Payoff (`1266..1545`):** Sweeping rising crane (`44→28mm f/3.2`) — dense opaque emerald-green plumes surge skyward and billow rapidly outward (`f=1275, 1383`), swallowing the sunlit concrete proving yard & barriers behind a vibrant, non-explosive wall of suspended colored dust (`1.325 s` visual payoff).
3. **Exact Director-Approved Verbatim Script (`77 words`, `25.75 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +6%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.53 s`):** *"Pull a smoke grenade's pin, and nothing inside actually explodes. A spring striker sparks a slow, cool chemical burn instead."*
   - **B2 (`6.66–14.10 s`):** *"Inside, sugar and an oxidizer burn gently through packed solid dye. That controlled heat vaporizes the dye into hot gas without charring it."*
   - **B3 (`14.30–21.11 s`):** *"Pressurized vapor shoots out the canister's top vent holes. Hitting cool air, it instantly condenses into billions of colored dye specks."*
   - **B4 (`21.24–24.43 s` + `1.325 s` billowing colored dust wall payoff):** *"It's not fire smoke at all. Just a blinding wall of colored dust."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **D-Minor / A-Phrygian tactical military orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_smoke.ogg`) featuring Contrabass, Pizzicato & Staccato Cello pulse, Tremolo Strings, Violins, French Horns, Low Brass/Trombones, Military Snare, Timpani, and Taiko with **exact `300 ms` `0.00000` digital BGM silence (`f=894..912`, `14.900..15.200 s`)** right before the 4-port pressurized vent eruption; layered real CC0/PD Foley (`cc0_glass_tap.wav`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_gunshot_a/b/c.wav`, `pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`) synced `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; physics communicated strictly through solid CNC cutaway layers, glowing `485°C` ember wave vs uncharred solid green dye cake, transparent rising vapor wisps inside the plenum, 4 circular top vent jet streams, and glittering condensed micro-dust clouds. Official channel mark **`"M18 // GOYAL S MO"`** physically painted as a matte ordnance stencil on the `-Y` canister face (`BRAND_LOCAL_OFFSET = (0.0, -0.0324, 0.058)`, **`Emission = 0.0`**, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), ending `1.36 s` early on the billowing smoke wall finale.

---

## 2. 4-Beat Cinematic Architecture (`1..1545` @ `60 fps`, `25.75 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_PIN_SPOON_STRIKER` | `1..395` | `0.00–6.58` | Sunlit Proving Yard Macro (`85→72→90 mm`): `1A (1..96)` gloved pin yank (`4`) off `"M18 // GOYAL S MO"` & spoon spring (`58`); `1B (97..200)` spoon pings across concrete (`108`), zero blast; `1C (201..395)` M201A1 spring striker snaps (`231`) sparking (`255`) slow delay fuse | `pin_pull=4`, `spoon_ping=58`, `canister_clunk=108`, `striker_snap=231`, `fuse_sizzle=255` |
| `B2_COOL_CHEM_SUBLIMATION` | `396..855` | `6.60–14.25` | CNC Vertical Cutaway (`74→82→86 mm`): `2A (396..625)` sheet-metal wall opens (`400`), `KClO3`/sugar gentle `485°C` ember (`479`) moves across pressed dye cake; `2B (626..855)` controlled heat cleanly sublimates solid dye into hot pressurized gas (`688`) with zero black charring | `cutaway_open=400`, `chem_burn_start=479`, `dye_sublimate=688` |
| `B3_VENT_JETS_CONDENSATION` | `856..1265` | `14.27–21.08` | 4-Port Vents & Micro-Dust Macro (`82→78→94→62 mm`): `3A (856..1034)` **exact `300 ms` `0.00000` BGM silence (`894..912`)** -> pressurized vapor shoots out 4 top vent holes (`912`); `3B (1035..1265)` hot gas hits `20°C` cool air (`1058`), instantly condensing into billions of colored dye specks (`1118`); cutaway seals 100% (`1264`) | `bgm_silence_start=894`, `bgm_resume=912`, `vent_eruption=912`, `cool_air_condense=1058`, `dust_condense_burst=1118`, `cutaway_close=1264` |
| `B4_COLORED_DUST_WALL_PAYOFF` | `1266..1545` | `21.10–25.75` | **Hero Colored Dust Wall Crane (`44→34→28 mm`)**: `4A (1266..1362)` intact canister pours dense luminous plumes upward (`1275`); `4B (1363..1545)` thick blinding wall of emerald dye dust billows across sunlit yard & concrete barriers (`1383`) | `smoke_wall_surge=1275`, `wall_full_billow=1383` |

---

## 3. Canonical World Coordinates & Verified M18 Physics
- **U.S. AN-M18 Smoke Grenade (`CAN_POS = (0.0, 0.0, 0.0)`, vertical `+Z`, `146 mm` total height):** Sheet-metal cylinder `R = 0.032 m` (`64 mm` OD), `H = 0.114 m`, machined cutaway wall `1.8 mm`, pressed `326 g` dye/chlorate/sugar/coolant cake `Z = 0.006..0.088 m`, hot vapor plenum `Z = 0.088..0.112 m`, 4 top circular vent ports at `R = 0.0185 m, Z = 0.114 m` (`45°, 135°, 225°, 315°`), M201A1 fuze head `Z = 0.114..0.146 m`, pull ring on `-X`, curved safety lever ("spoon") hinged on `+X`. Camera strictly on `-Y` looking `+Y`.
- **Mode C Proving Yard:** Weathered sunlit concrete slab `Z = 0.000 m`, tactical concrete Jersey barriers at `Y = +6.20 m`, burlap sandbag emplacement, arid proving-ground perimeter under `kloofendal_48d_partly_cloudy_puresky`.

---

## 4. Verified Smooth PBR Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit proving yard IBL).
- **Smooth Verified 2K Box-Projected PBR Materials (ZERO `metal_plate`, `PaintedMetal012`, `Metal058C`):** `PaintedMetal006` (olive-drab M18 canister + green identification collar), `Metal009` (machined steel M201A1 fuze, spring striker, cotter pin & spoon), `Metal038` & `Metal049A` (inner sheet-metal liner, CNC cutaway bevels & top vent ports), `concrete_floor_worn_001` (sunlit concrete proving yard), `concrete_wall_006` (tactical concrete Jersey barriers), `aerial_rocks_04` (distant arid range perimeter), `hessian_230` (tactical sandbags).
- **Audio Samples (`audio/samples/`):** `bgm_smoke.ogg`, `cc0_glass_tap.wav`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `pd_water_bubbles.wav`, `pd_water_plunge.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`.
- **QA Hero Frames (`9`):** `(42, 138, 270, 510, 738, 948, 1146, 1314, 1476)`.
