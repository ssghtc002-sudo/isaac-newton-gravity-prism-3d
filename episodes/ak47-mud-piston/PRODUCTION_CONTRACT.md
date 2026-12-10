# PRODUCTION CONTRACT — `ak47-mud-piston` (V19 Native 4K)

- **Episode Slug:** `ak47-mud-piston`
- **Title:** How an AK-47 Fires Even Packed With Mud
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_ak47_mud_piston_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.6–6.8`, `use_motion_blur = True`).
- **SSOT:** [`src/ak47_contract.py`](src/ak47_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Overcast Forest Trench Daylight** (`forest_slope` 32-bit `.exr` HDRI driving wet mud sheen, oiled blued steel, birch plywood grain, and amber gas reflections, paired with crisp directional sun-break key + cool forest canopy fill + warm incandescent bore/gas-block practical bounce).
2. **Hero Signature Money-Shot:** Real 12-part Blendkit AK-47 (`a4a305b4-4537-4298-b2cf-e9e7cdb13cba`, `0.87 m` upright along `+X` bore axis, right-side ejection port & charging handle facing camera `-Y`) with **selective smoked-glass barrel & dust-cover cutaway** exposing the solid long-stroke steel gas piston (`Z = +0.032 m`), two-lug rotating bolt (`0° → 35°`), and compressed helical recoil spring — tracked by a **unique U-turn Bullet-Time One-Take**: racing forward down the lower barrel, climbing vertically at the gas port (`X = +0.235 m`), whipping *backward* along the upper piston tube, hovering outside the open port as brass ejects and wide loose receiver tolerances shove wet dark mud chunks flying cleanly out, then pulling back to reveal the receiver stencil `"GOYAL S MO • 7.62"`.
3. **Direct Word-1 Mechanism Script (`~59 words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.10–3.85 s`):** *"When you fire an AK-47, the bullet races down the barrel past a tiny gas port."*
   - **B2 (`3.95–7.95 s`):** *"Superheated gas blasts upward through the tube, slamming a heavy steel piston straight backward."*
   - **B3 (`8.10–12.25 s`):** *"That piston twists the bolt open, kicking out the brass while wide gaps shove wet mud straight out."*
   - **B4 (`12.60–15.85 s`):** *"A thick spring snaps the bolt forward—reloading cleanly, even in filthy trenches."*
4. **Orchestral & Real-Foley Sonic Palette:** Tense low-brass & contrabass mechanical pulse (`FluidSynth` orchestral score) + crisp metallic trigger click, muffled trench ignition thump, pressurized gas hiss, heavy forged-steel piston clank, spinning brass ping, wet mud splats, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, and an authoritative spring-driven steel bolt-lock clack (`f = 875`).
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through selective cutaway glass, molten amber-gold AgX gas flow, physical piston/cam-slot rotation, and ballistic mud clearance. Official channel mark **`"GOYAL S MO • 7.62"`** physically stamped/engraved on the right-side steel receiver at `(-0.115, -0.019, -0.008)` (zero 2D watermark).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_BORE_RACE` | `1..230` | `0.00–3.83` | Low front-3/4 receiver macro (`42→54 mm, f/5.6–6.4`): trigger squeezes (`f=14..26`), primer ignites (`f=28`), 7.62 mm copper bullet races down smoked-glass barrel (`X = -0.020 → +0.235 m`) trailing molten amber-gold gas | `trigger_pull=14`, `trigger_break=26`, `shot_fire=28` |
| `B2_GAS_PISTON` | `231..480` | `3.85–8.00` | **Vertical Climb & Reverse-Whip (`56→58 mm, f/6.6–6.8`)**: bullet clears gas port (`f=235`), superheated gas blasts UP (`Z = 0 → +0.032 m`) into gas block and slams heavy steel long-stroke piston rearward (`dx = 0 → -0.105 m`) | `gas_port_hit=235`, `piston_slam=290`, `bolt_unlock=450` |
| `B3_BOLT_MUD_EJECT` | `481..730` | `8.02–12.17` | **High-3/4 Ejection-Port Hover (`50→46 mm, f/6.3–6.0`)**: cam slot twists rotating 2-lug bolt (`0° → 35°`), spent brass spins cleanly out open port (`f=460..620`), while wide loose receiver gaps shove 14 wet dark mud chunks flying outward | `casing_eject=460`, `mud_burst=520` |
| `B4_SPRING_CHAMBER` | `731..960` | `12.18–16.00` | **Climax Hold → Hero Pull-Back Reveal (`48→38 mm, f/6.2–5.8`)**: `333 ms` silence (`f=735..755`), thick helical recoil spring snaps carrier forward (`f=760..875`) chambering fresh shiny brass round, pulling out to showcase full AK-47 & `"GOYAL S MO • 7.62"` | `bgm_silence_start=735`, `bgm_resume=755`, `spring_snap=760`, `fresh_round_feed=815`, `bolt_clack_shut=875` |

---

## 3. Canonical World Coordinates & Blendkit Alignment

- **Blendkit AK-47 (`a4a305b4-4537-4298-b2cf-e9e7cdb13cba`):** 12 separate meshes (`Barrel`, `Breechblock`, `Detail`, `Dust Cover`, `Fire Selector`, `Grip`, `Handguard`, `Plane.001` [Magazine], `Receiver`, `Sights`, `Stock`, `Trigger`).
- **Native Bounds:** `min = (-0.1069, -0.4349, -0.0327)`, `max = (+0.1069, +0.4349, +0.0327)`, `size = (0.2138, 0.8698, 0.0654) m`.
- **World Alignment Transform:** Rotate XYZ Euler `(+90°, -90°, 0°)` (`native -Y → +X muzzle`, `native +X → +Z up`, `native +Z → -Y camera-facing ejection side`) and apply `Z_shift = -0.0520 m` so bore sits cleanly on `(Y = 0, Z = 0)`.
- **Verified Landmarks:**
  - Stock butt: `X = -0.435 m` | Muzzle: `X = +0.435 m` (`0.870 m` total length)
  - Chamber: `X = -0.020 m` | Gas port: `X = +0.235 m` | Upper gas piston tube: `Z = +0.032 m`
  - Ejection port: `(-0.015, -0.018, +0.010)` facing camera `-Y`
  - Receiver brand mark `"GOYAL S MO • 7.62"`: `(-0.115, -0.019, -0.008)`

---

## 4. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **Hero Rifle:** Blendkit `a4a305b4-4537-4298-b2cf-e9e7cdb13cba` (12-part AK-47).
- **Hero Cartridge:** Blendkit `4f000bdf-e84f-4f94-a880-c105f9ad4560` (multi-part brass casing & copper bullet, scaled to 7.62×39 mm silhouette).
- **32-bit `.exr` HDRI:** Poly Haven `forest_slope` (overcast forest trench IBL).
- **2K Box-Projected PBR Materials:** `metal_plate` (stamped blued receiver & forged steel piston), `wood_plank_wall` (laminated birch handguard & buttstock), `brown_mud_leaves_01` (wet dark trench mud chunks & receiver splatter).
- **QA Hero Frames (`8`):** `(18, 65, 240, 340, 495, 585, 790, 910)`.
