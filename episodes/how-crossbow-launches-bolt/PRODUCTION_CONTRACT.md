# PRODUCTION CONTRACT — `how-crossbow-launches-bolt` (#20, V19 Native 4K)

- **Episode Slug:** `how-crossbow-launches-bolt`
- **Title:** How a Crossbow Launches a Bolt So Hard
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`)
- **Audio Version:** `v1_crossbow_launches_bolt_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/crossbow_contract.py`](src/crossbow_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Pine Timber Archery Range** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.9°` golden afternoon sun slicing through Scots pines across a weathered timber shooting lane, sandy-loam range floor, and CNC-machined crossbow aluminum/fiberglass textures), using in-place solid CNC trigger-housing cutaways and internal limb flexural-strain glow with **zero void teleports**.
2. **Hero Signature Money-Shot:** True-scale **`200 lb` (`890 N`) Tactical Recurve Crossbow (`"GOYAL S MO X-BOW"` stenciled cleanly along the CNC 6061-T6 aluminum riser side flank)** firing a `400-grain` steel-tipped carbon bolt at **`305 mph` (`447 fps` / `136.3 m/s`)** inside one continuous sunlit timber range:
   - **200-lb Draw & Fiberglass Limb Flexural Storage (`~174 J`)**: Pulling the inextensible Dyneema bowstring back `14.85 in` (`0.377 m` power stroke, `0.000 mm` string stretch) bends two stiff laminated fiberglass limbs `23°` rearward (`20° → 43°`), lighting a diegetic amber-orange internal flexural-strain glow inside the bent limbs — NOT the taut string.
   - **CNC Steel Latch / Nut Lock & Calm Aim**: Solid CNC side-plate cutaway slides open to expose the hardened `4140` steel rotary latch locking `200 lbs` of static force dead still (`*CLACK*`), sealing cleanly as the shooter aims effortlessly without fighting the heavy draw weight.
   - **`<1 ms` Sear Drop, Violent Limb Snap & `305 mph` Bullseye *THWACK***: **Exact `300 ms` `0.00000` digital BGM silence (`f = 932..950`, `15.533..15.833 s`)** right as the trigger finger takes up slack -> razor-sharp **`<1 ms` (`0.8 ms`) steel catch drop** (`f = 950`) -> cutaway seals 100% -> bent fiberglass limbs snap straight (`f = 1134`), whipping the steel-tipped bolt down the rail (`f = 1142..1229`) and across the sunlit timber lane at **`305 mph`** into dead-center archery bullseye penetration (`f = 1442`) with damped carbon shaft quiver.
3. **Exact Director-Approved Verbatim Script (`78 words`, `26.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +5%`, `atempo = 1.000`):**
   - **B1 (`0.08–7.11 s`):** *"Pulling a crossbow string back bends two stiff fiberglass limbs tight. That pull packs huge elastic energy into the limbs, not the string."*
   - **B2 (`7.42–14.39 s`):** *"The taut string locks behind a steel latch, holding hundreds of pounds still. Now the shooter aims calmly without fighting that heavy draw weight."*
   - **B3 (`14.92–21.43 s`):** *"Squeezing the trigger drops the steel catch in one millisecond. The bent limbs snap straight, whipping a steel-tipped bolt down the rail."*
   - **B4 (`21.80–24.34 s` + `1.66 s` bullseye impact payoff):** *"It rockets out at over 300 miles per hour."*
4. **Orchestral & Real-Foley Sonic Palette:** Original taut **D-minor / A-Phrygian** rhythmic **Pizzicato Strings + Driving Cello + Tremolo Strings + French Horns + Low Brass + Timpani + Taiko** FluidSynth orchestral score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_crossbow_launches_bolt.ogg`) with **exact `300 ms` true digital BGM silence (`f = 932..950`, `15.533..15.833 s`, peak `0.00000`)** right before the `<1 ms` trigger latch drop; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) synced `±1f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through inextensible string kinematics, internal fiberglass strain luminescence, CNC steel latch cutaway, `<1 ms` sear drop, violent limb unflex, and bullseye bolt penetration. Official channel mark **`"GOYAL S MO X-BOW"`** physically stenciled in matte tactical white on the CNC aluminum riser flank (`local (0.215, -0.0223, 1.352)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), clearing cleanly `1.66 s` early on the bullseye payoff.

---

## 2. 4-Beat Cinematic Architecture (`1..1560` @ `60 fps`, `26.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_LIMB_DRAW_ELASTIC_STORE` | `1..444` | `0.00–7.40` | Mode C Pine Range (`40 mm, f/3.4–3.6`): `1A (1..222)` macro string pull bending stiff fiberglass limbs `20°→43°` under `200 lb` draw; `1B (223..444)` diegetic flexural-strain glow lights up inside bent fiberglass limbs (zero glow in inextensible string) | `draw_start=6`, `limb_bend_peak=90`, `elastic_glow_start=225`, `elastic_glow_peak=282` |
| `B2_STEEL_LATCH_CALM_AIM` | `445..890` | `7.42–14.83` | CNC Trigger Cutaway & Calm Aim (`54→36 mm`): `2A (445..682)` solid CNC side-plate opens exposing taut string locking behind hardened `4140` steel latch (`f=486`), sealing 100% (`f=676`); `2B (683..890)` shooter aims calmly along sunlit pine lane without fighting `200 lb` load | `latch_cutaway_open=446`, `latch_clack_lock=486`, `latch_cutaway_close=676`, `calm_aim_settle=730`, `breath_hold_start=872` |
| `B3_SEAR_DROP_LIMB_SNAP` | `891..1302` | `14.85–21.70` | **Hero Climax (`56→38 mm`)**: `3A (891..1090)` trigger squeeze (`f=896`) into **exact `300 ms` `0.00000` BGM silence (`f=932..950`)** -> `<1 ms` hardened steel sear drop (`f=950`) -> cutaway seals 100% (`f=1084`); `3B (1091..1302)` exterior limb snap (`f=1134`) whipping steel-tipped carbon bolt down rail (`f=1142..1229`) | `trigger_cutaway_open=891`, `trigger_squeeze_start=896`, `bgm_silence_start=932`, `bgm_resume=950`, `trigger_sear_drop=950`, `trigger_cutaway_close=1084`, `limb_snap_start=1134`, `bolt_rail_launch=1142`, `bolt_muzzle_exit=1229` |
| `B4_BOLT_300MPH_BULLSEYE` | `1303..1560` | `21.72–26.00` | Downrange Bullseye Payoff (`36→38 mm`): bolt rockets past camera (`305 mph` Doppler pass `f=1321`) and slams dead-center into layered archery bullseye target (`f=1442`) with damped carbon-shaft quiver through `f=1560` | `bolt_doppler_pass=1321`, `target_bullseye_hit=1442` |

---

## 3. Canonical World Coordinates & Verified Crossbow Physics Specs
- **Sunlit Pine Timber Range:** Ground `Z = 0.000 m`, shooting lane aligned strictly along **`+X`**; camera locked strictly on **`-Y`** looking **`+Y`** (180° axis).
- **Shooter & Crossbow Assembly:** Shooter at `(-0.520, 0.000, 0.000)` facing `+X`; crossbow flight rail along `Y = 0.000, Z = 1.380 m`; front CNC 6061-T6 aluminum riser at `X = +0.440 m` stenciled **`"GOYAL S MO X-BOW"`** at `(0.215, -0.0223, 1.352)`.
- **Verified Mechanics:** `200 lb (890 N)` peak draw weight; `14.70 in (0.3735 m)` power stroke (`STRING_BRACE_X = 0.3045 m → STRING_LATCH_X = -0.0690 m`); constant inextensible Dyneema half-string length `0.4068 m` (`0.000 mm` stretch across all 1560 frames); `~174 J` elastic potential energy stored in cantilevered fiberglass limbs; `<1 ms (0.8 ms)` hardened `4140` steel rotary latch drop at `LATCH_POS = (-0.069, 0.000, 1.380)`; `400-grain (25.9 g)` `0.500 m` carbon bolt with `100-grain` steel field point exiting rail at `305 mph (447 fps / 136.3 m/s)`.
- **Downrange Bullseye Archery Target:** Layered high-density foam/straw target block mounted on weathered pine A-frame at **`TARGET_POS = (8.400, 0.000, 1.360)`** (`radius = 0.420 m`), backed by timber berm at `X = 11.5 m`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit pine range sky).
- **2K Box-Projected PBR Materials:** `brown_mud_leaves_01` (pine range floor), `stained_pine` (timber bench & A-frame target stand), `Metal046B` (anodized gunmetal CNC chassis & riser), `Metal038` (brushed aluminum flight rail & cutaway bevels), `Fabric004` (woven carbon-fiber limbs & bolt shaft), `Metal009` (hardened 4140 steel latch/sear & bolt field point), `Rope001` (braided Dyneema bowstring & serving), `ThatchedRoof001A` (coiled straw archery target).
- **Audio Samples (`audio/samples/`):** `bgm_how_crossbow_launches_bolt.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(96, 312, 510, 780, 960, 1146, 1260, 1464)`.
