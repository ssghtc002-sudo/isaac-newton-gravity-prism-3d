# PRODUCTION CONTRACT — `how-pistol-works` (#01, V19 Native 4K)

- **Episode Slug:** `how-pistol-works`
- **Title:** How a Pistol Works
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1680` frames (`28.00 s`)
- **Audio Version:** `v2_how_pistol_works_28s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/2.2–6.4`, `use_motion_blur = True`).
- **SSOT:** [`src/pistol_contract.py`](src/pistol_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Tactical Bench** (`kloofendal_48d_partly_cloudy_puresky_4k.exr` 32-bit sky HDRI + crisp `0.8°` afternoon sunlight + warm oiled oak gunsmith bench `wood_table_001` + weathered range bay concrete `concrete_floor_worn_001` + brushed nitride steel `metal_plate`, ZERO muddy grey volume haze).
2. **Hero Signature Money-Shot:** Real 22-island Blendkit 9mm semi-automatic pistol (`57046a86-0d6b-4253-a105-462afcfe3c26`, scaled `0.72×` to exact `208.8 mm` along `+X` bore axis, CNC-beveled solid right-side cutaway facing camera `-Y`) exposing the full 7-step firing & cycling symphony inside one continuous sunlit range world: trigger bar & sear latch release → spring-loaded striker pin smashing the brass primer → 35,000 PSI chamber gas rocketing the copper-jacketed 9mm bullet down the rifled barrel → steel slide kicking straight backward → Browning tilting barrel unlocking as the extractor claw flings spent brass sideways → cutaway dive into the grip showing the zigzag magazine spring pushing the next round upward → recoil spring slamming the slide forward into battery → wide downrange silent slow-mo payoff as the spinning copper 9mm bullet punches STRAIGHT THROUGH the center of the startled dummy's seated crimson cap crown (leaving charred entry/exit holes, red fabric-fiber shreds & supersonic exit smoke jet while the cap jolts `+6°` and stays on his head).
3. **Direct Word-1 Mechanism Script (`75 words`, `28.00 s`, ZERO meta-intros, natural `en-US-BrianNeural` at `+4%`, `atempo=1.000`, silent 3.8s visual payoff tail):**
   - **B1 (`0.12–6.96 s`):** *"Pull a pistol's trigger, and a hidden latch releases a spring-loaded pin. It smashes the brass primer, igniting packed powder instantly."*
   - **B2 (`7.30–17.19 s`):** *"Thirty-five thousand PSI of gas rockets the bullet down the barrel. That same kick slams the steel slide straight backward. As the barrel unlocks, a claw flings spent brass out sideways."*
   - **B3 (`17.48–23.96 s`):** *"Inside the grip, a zigzag spring pushes the next round upward. The recoil spring slams the slide forward, loading the next shot."*
   - **B4 (`24.02–28.00 s`):** *(Pure silent slow-mo visual payoff — zero VO/subtitles; 9mm bullet pierces straight through seated crimson cap crown!)*
4. **Orchestral & Real-Foley Sonic Palette:** Real `FluidSynth` (`FluidR3_GM.sf2`) **D-Minor Sunlit Tactical Clockwork & Brass** orchestral score with **exact `300 ms` true digital BGM silence (`f = 1440..1458`)** before the Beat 4 payoff, mastered via `studio_sfx_engine.master_zackd_mix` with 100% real CC0 studio Foley (`assets/sfx_library/`: `gun_click_sear.wav`, `spring_release.wav`, `metal_latch_snap.wav`, `fire_whoosh_ignite.wav`, `gunshot_pistol.wav`, `bullet_whizz.wav`, `gun_cock_slide.wav`, `brass_casing_drop.wav`, `fabric_whip_flapping.wav`, `cinema_sub_drop.wav`, `wind_rush_freefall.wav`) synced `±1 frame` to `EV` (0 synthetic violations).
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques and ZERO 2D watermarks. Official channel mark **`"GOYAL S MO 9MM"`** laser-etched physically on the brushed steel slide at `(0.0940, -0.01033, -0.0092)`.
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390` (`Y = 1500 px`, `NDC Y = -0.562`), `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow; drops `~4.0 s` early for clean silent visual finale.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..1680` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TRIGGER_IGNITION` | `1..432` | `0.00–7.20` | Macro Mute-Test trigger/sear/striker cutaway (`52→64 mm, f/5.2–5.4`): trigger pull (`f=8`), sear latch drop (`f=129`), striker release (`f=196`), brass primer smash (`f=242`), packed powder flash (`f=323`) | `trigger_start=8`, `sear_latch_release=129`, `striker_release=196`, `primer_strike=242`, `powder_ignite=323` |
| `B2_GAS_RECOIL_EJECT` | `433..1044` | `7.22–17.40` | Chamber-to-Ejection Tracking Cutaway (`50→44 mm, f/5.6–6.0`): 35,000 PSI blast rockets 9mm bullet down rifled barrel (`f=551→621`), slide kicks backward (`f=699→782`), Browning barrel unlocks (`f=869`), claw flings brass sideways (`f=923→991`) | `bullet_launch=551`, `muzzle_exit=621`, `slide_kick_back=699`, `slide_full_rear=782`, `barrel_unlock=869`, `casing_eject=923`, `brass_bench_bounce=991` |
| `B3_MAG_FEED_CHAMBER` | `1045..1440` | `17.42–24.00` | Grip Cutaway Dive & Battery Slam (`48→40 mm, f/5.6–5.8`): dive into polymer grip exposing zigzag spring pushing next 9mm round up (`f=1151→1217`), rise to recoil guide rod slamming slide forward (`f=1306`) & locking chamber shut (`f=1383`) | `mag_spring_push=1151`, `round_feed_top=1217`, `recoil_slide_forward=1306`, `chamber_lock_shut=1383` |
| `B4_DUMMY_HAT_PAYOFF` | `1441..1680` | `24.02–28.00` | **Hero Pull-Back & Through-the-Cap Pierce (`40→46 mm, f/3.4`)**: `300 ms` BGM silence (`f=1440..1458`), sunlit range reveal as spinning 9mm bullet punches straight through seated cap crown (`f=1526..1534`), charred entry/exit holes appear at `f=1530`, cap jolts `+6°` & stays seated, red fabric shreds & supersonic smoke blast out exit while startled dummy blinks & gasps | `bgm_silence_start=1440`, `bgm_resume=1458`, `dummy_hat_bonk=1530` |

---

## 3. Canonical World Coordinates & Verified Assets
- **Hero Pistol (`Blendkit 57046a86-0d6b-4253-a105-462afcfe3c26`):** Scale `0.72×` (`208.8 mm`), Euler `(+90°, -90°, 0°)`, shift `(0.0, +0.0130, -0.0465) m`, bore along `+X` at `(Y=0, Z=0)`, cutaway facing `-Y`.
- **Landmarks:** Rear tang `X=-0.0534`, Backplate `X=-0.0381`, Chamber `X=+0.0365`, Ejection port `(0.0612, -0.0110, +0.0040)`, Muzzle `X=+0.1554`, Slide stroke `-0.0440 m`, Grip magazine centerline `X=-0.0145, Z=-0.095..-0.012`, Recoil guide rod `X=+0.055..+0.145, Z=-0.0145`, Laser-etched slide mark `"GOYAL S MO 9MM"` at `(0.0940, -0.01033, -0.0092)`.
- **Downrange Startled Test Dummy (`Blendkit a748124d-1a85-41f8-859f-77b2f457ac05`):** Positioned at `(1.450, +0.040, -1.7650) m` with crimson cap seated at `(1.430, +0.005, -0.032) m` so bore `(Y=0, Z=0)` pierces dead-center through the cap crown (`37 mm` above hairline), facing `-30°` front-3/4 toward pistol & camera.
- **Verified Assets:** Blendkit 9mm cartridge `4f000bdf-e84f-4f94-a880-c105f9ad4560`; Poly Haven 4K HDRI `kloofendal_48d_partly_cloudy_puresky`; 2K PBR `metal_plate`, `wood_table_001`, `concrete_floor_worn_001`.
- **QA Hero Frames (`11`):** `(36, 136, 244, 336, 560, 585, 760, 945, 1185, 1345, 1545)`.
