# PRODUCTION CONTRACT — `how-landmine-explodes` (#07, V19 Native 4K)

- **Episode Slug:** `how-landmine-explodes`
- **Title:** How a Landmine Explodes
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`)
- **Audio Version:** `v1_landmine_explodes_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/landmine_contract.py`](src/landmine_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Overcast Proving Ground Dirt Trench** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI overcast sky + crisp diffused `1.1°` directional overcast-break key + damp trench clay bounce + subterranean cutaway cavity fill), shifting dynamically from damp dark-earth cutaway contrast in Beats 1–2 into wide overcast proving-ground airburst illumination and AgX amber-gold detonation flash in Beats 3–4 (ZERO muddy volume haze blobs).
2. **Hero Signature Money-Shot:** True-scale **Valmara-69 / OZM-72 Anchored Steel-Tether Bounding Landmine** (`Ø 130 mm × 190 mm` buried steel pot, `Ø 114 mm × 165 mm` jumping steel fragmentation canister with CNC solid wall-thickness `-Y` cutaway, 5-prong tilt/pressure fuze spider, brass shear pin, coiled striker spring, bottom lifting charge, `3 ft / 0.914 m` anchored braided steel tether wire, and pre-scored 360° fragmentation sleeve) delivering a **3-Stage Mechanical Climax**:
   - **Boot Prong Bend → Brass Pin Snap → Coiled Spring Striker Slam & Muffled Lifting Charge Launch** (canister explodes out of trench soil `3 ft` straight up to waist height),
   - **Anchored Steel Tether Zip-Snap & Mid-Air Detonator Yank → 360° Waist-Height Airburst** (full horizontal ring of molten-rim steel fragments & AgX amber-gold shockwave),
   - **YouTube-Safe `@zackdfilms` Comedic Crash-Test Dummy Tumble Payoff** (high-vis articulated crash-test dummy blown backward over sandbags with kicking boots and clattering safety helmet).
3. **Exact Director-Approved Verbatim Script (`79 words`, `26.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +6%`, `atempo = 1.000`):**
   - **B1 (`0.08–6.48 s`):** *"When a heavy boot bends a buried landmine prong, a brass pin snaps. A coiled spring slams a striker straight into the primer."*
   - **B2 (`6.68–13.47 s`):** *"Instead of exploding underground where dirt blocks it, a small charge fires. It launches the steel canister three feet up to waist height."*
   - **B3 (`13.72–23.09 s`):** *"Trailing below, an anchored steel wire suddenly snaps tight. That sharp yank triggers the internal detonator mid-air. Instantly, the hovering canister erupts outward in a full circle."*
   - **B4 (`23.22–25.41 s` + `0.59 s` outro):** *"Our crash-test dummy goes tumbling backward."*
4. **Orchestral & Real-Foley Sonic Palette:** Tense suspenseful orchestral strings (contrabass pedal, spiccato cello ostinato, tremolo strings, sharp violins), crisp military marching snare, and deep timpani (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_landmine_explodes.ogg`) with **exact `300 ms` true digital BGM silence (`f = 1170..1188`, peak `0.00000`)** right before the mid-air 360° airburst; layered real CC0/PD Foley (`pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`) for overcast proving-ground wind, boot dirt crunch, steel prong bend + brass pin snap, coiled spring striker click, muffled underground lifting pop, soil eruption, steel tether zip-snap, mid-air detonator click, 360° airburst concussion, and comical crash-test dummy ragdoll thuds & helmet clatter.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC wall-thickness cutaway, brass shear-pin fracture, coiled spring travel, lifting-charge plume, taut steel tether vibration, and 360° fragment ring. Official channel mark **`"GOYAL S MO V-69"`** physically stenciled in military-yellow ordnance lettering on the `-Y` curved steel canister body (rises with the mine to waist height; zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1560` @ `60 fps`, `26.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_BOOT_PRONG_PIN` | `1..396` | `0.00–6.60` | Macro trench soil & cutaway dive (`68→82 mm`): heavy combat boot heel crunches dirt (`f=34`), bends Valmara-69 steel prong (`f=52`), brass shear pin snaps (`f=184`), coiled spring unleashes (`f=253`) slamming striker (`f=271`) into primer (`f=363`) | `boot_step_crunch=34`, `prong_bend=52`, `pin_snap=184`, `spring_release=253`, `striker_slam=271`, `primer_pop=363` |
| `B2_LIFTING_CHARGE_LAUNCH` | `397..822` | `6.62–13.70` | Underground cross-section → rising vertical tracking (`58→42 mm`): dirt cutaway highlights underground damping, bottom lifting charge fires (`f=595`), steel canister `"GOYAL S MO V-69"` bursts through soil (`f=651`) and launches `3 ft` (`0.914 m`) up to waist height (`f=774`) | `lifting_charge_fire=595`, `dirt_burst=651`, `waist_height_apex=774` |
| `B3_TETHER_YANK_AIRBURST` | `823..1392` | `13.72–23.20` | Low-angle tether close-up → cutaway pull-pin → 360° airburst climax (`54→36 mm`): anchored steel wire uncoils (`f=850`), snaps taut (`f=964`), sharp yank triggers mid-air internal detonator (`f=1115`) → **exact `300 ms` BGM silence (`f=1170..1188`)** → hovering canister erupts outward in full 360° circle (`f=1188`, `f=1284`) | `tether_zip=850`, `tether_yank=964`, `detonator_click=1115`, `bgm_silence_start=1170`, `bgm_resume=1188`, `airburst_boom=1188`, `shrapnel_ring=1284` |
| `B4_DUMMY_TUMBLE_PAYOFF` | `1393..1560` | `23.22–26.00` | Wide proving-ground trench reaction (`32→35 mm`): blast wave sends articulated crash-test dummy tumbling backward over sandbag berm (`f=1395`), bouncing twice (`f=1446`, `f=1494`) as safety helmet pops off and clatters across trench stones (`f=1518`) | `dummy_launch=1395`, `dummy_thud_1=1446`, `dummy_thud_2=1494`, `helmet_clatter=1518` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (Valmara-69 / OZM-72)
- **Mine Axis:** Vertical `+Z` centered at `(X = 0.0, Y = 0.0)`; trench dirt surface at `Z = 0.000 m`; cutaway views from `-Y` looking `+Y`.
- **Buried Outer Guide Pot:** `Ø 130 mm` (`R = 0.065 m`), `Z = -0.190..0.000 m`; anchor baseplate at `Z = -0.182 m`.
- **Jumping Steel Canister (`GOYAL S MO V-69`):** `Ø 114 mm` (`R = 0.057 m`), height `0.165 m`; buried center `Z = -0.092 m` → waist-height apex center `Z = +0.914 m` (`3.00 ft`).
- **5-Prong Tilt/Pressure Spider:** Protrudes `Z = 0.000..+0.042 m` above soil; brass shear pin at `Z = -0.022 m`; striker travel `Z = -0.024..-0.082 m`; primer at `Z = -0.082 m`; lifting charge at `Z = -0.160 m`.
- **Anchored Braided Steel Tether:** Bottom fixed at `(0.0, 0.0, -0.182 m)`, top linked to internal detonator pull-pin (`Z_canister - 0.060 m`), snaps taut at exact `0.914 m` (`3.00 ft`) elevation.
- **Crash-Test Dummy & Sandbag Berm:** Dummy stands at `X = +0.58 m` (right combat boot stepping onto prong at `X = 0.00, Z = +0.042 m`), recoils/tumbles backward to `X = +2.85 m` over sandbag barricade at `X = +1.75 m`; helmet clatters to `X = +3.35 m`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K overcast proving-ground daylight).
- **Staged 3D Assets (`assets/`):** `bounding_mine_ozm72.glb`, `bounding_mine_prom1.glb`, `sandbags_barricade.glb`, `mhclo/{boots_combat,hair_short04,pants_cargo,shirt_tactical}`.
- **2K Box-Projected PBR Materials:** `metal_plate` (weathered ordnance steel canister & cutaway walls), `rusty_metal_02` (buried guide pot & scorched sleeve), `aerial_rocks_04` / `mud_cracked_dry_03` (proving-ground trench dirt & soil strata), `brass` machined pin & primer.
- **Audio Samples (`audio/samples/`):** `bgm_how_landmine_explodes.ogg`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`.
- **QA Hero Frames (`8`):** `(60, 192, 363, 651, 880, 1115, 1215, 1465)`.
