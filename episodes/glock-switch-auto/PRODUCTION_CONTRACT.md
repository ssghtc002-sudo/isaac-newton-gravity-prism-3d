# PRODUCTION CONTRACT — `glock-switch-auto` (V19 Native 4K)

- **Episode Slug:** `glock-switch-auto`
- **Title:** How a Tiny Metal Switch Turns a Pistol Full-Auto
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_glock_switch_auto_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.8–6.8`, `use_motion_blur = True`).
- **SSOT:** [`src/glockswitch_contract.py`](src/glockswitch_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).
- **Educational Scope:** Strictly high-level mechanical educational overview explaining why a semi-auto pistol normally stops after 1 shot and how overriding the trigger-bar / striker sear produces continuous cycling (zero fabrication steps, blueprints, or machinist dimensions).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C/D — Precision CNC Gunsmith Machine Shop** (`machine_shop_02_4k.exr` 32-bit HDRI driving sapphire glass, brushed nitride steel, crimson-anodized titanium, and 9mm brass sheen, paired with a warm `3000K` tungsten bench lamp key vs cool `6200K` steel daylight fill and brushed-steel bench mat & caliper tools bokeh at `Y = +1.8..+8.5 m`).
2. **Hero Signature Money-Shot:** Real Blendkit Glock pistol (`57046a86-0d6b-4253-a105-462afcfe3c26`, scaled `0.72×` to exact `208.8 mm` upright along `+X` bore axis, right-side ejection port & sapphire-glass rear cutaway facing camera `-Y`) exposing the Safe-Action **cruciform trigger bar**, **spring-loaded striker lug**, and **angled connector disconnector** — tracked by a **unique Rear-Backplate Orbital One-Take** as a CNC-anodized crimson/titanium **auto-sear selector block** snaps onto the slide rear, clicks ON, drops its spring-loaded internal steel trip arm, and in ultra-slow-mo forces the trigger bar down on every forward slide slam to fire 4 synchronized golden brass-ribbon shots at 1200 RPM while the trigger stays held back.
3. **Direct Word-1 Mechanism Script (`75 words` / `~47 content words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.08–3.92 s`):** *"Normally, a semi-automatic pistol fires just one bullet per trigger pull because an internal lever disconnects the striker."*
   - **B2 (`4.04–7.92 s`):** *"Snap a tiny selector block onto the back of the slide, and a hidden steel arm reaches straight down inside."*
   - **B3 (`8.04–12.22 s`):** *"Now, every time the slide slams forward, that tiny arm trips the striker automatically before you ever release the trigger."*
   - **B4 (`12.60–15.85 s`):** *"In under two seconds, one simple metal cam turns a controlled pistol into a twelve-hundred-round-per-minute machine gun."*
4. **Orchestral & Real-Foley Sonic Palette:** Precision ticking cello/marimba mechanical ostinato (`FluidSynth` orchestral score) + crisp steel sear click, single 9mm bench shot & brass clatter, metallic dovetail slide-on snap, tactile selector detent click, spring-loaded trip-arm release snap, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, and a roaring 4-shot 1200 RPM rhythmic burst with cascading brass pings.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics communicated purely via sapphire-glass rear cutaway, brushed-vs-crimson alloy contrast, spring compression, and glowing sear contact highlights. Official channel mark **`"GOYAL S MO 9MM"`** laser-etched physically on the brushed steel slide at `(0.0950, -0.0108, -0.0035)` (zero 2D watermark).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SEMI_DISCONNECT` | `1..240` | `0.00–4.00` | Front-3/4 sapphire cutaway macro (`44→52 mm, f/5.8–6.3`): single 9mm shot fires (`f=36`), slide kicks back (`f=58`), connector disconnects trigger bar, and striker locks safely cocked on cruciform sear (`f=142`) even while trigger stays held | `semi_shot_fire=36`, `semi_slide_back=58`, `semi_sear_catch=142` |
| `B2_SWITCH_INSTALL` | `241..480` | `4.02–8.00` | **Rear-3/4 Backplate Orbital Swing (`54→55 mm, f/6.4–6.5`)**: crimson/titanium selector block slides flush onto slide backplate (`f=248..325`), horizontal selector button clicks ON (`f=360`), dropping internal steel trip arm straight down inside rear frame | `switch_click_on=360` |
| `B3_AUTO_SEAR_TRIP` | `481..740` | `8.02–12.33` | **Signature Rear-Cutaway Money-Shot (`54→56 mm, f/6.5–6.8`)**: trigger stays continuously held back, shot fires (`f=502`), slide cycles rearward (`f=532`), and on ultra-slow-mo forward slam the steel trip arm forces trigger bar down (`f=636`) releasing striker automatically | `auto_shot_1=502`, `auto_slide_cycle_1=532`, `auto_sear_trip=636` |
| `B4_FULL_AUTO_BURST` | `741..960` | `12.35–16.00` | **Hero Pull-Back Brass-Ribbon Crescendo (`48→38 mm, f/6.3–5.8`)**: `333 ms` silence (`f=735..755`), 4 rapid-fire slow-mo shots (`f=762, 796, 830, 864`), 4 golden 9mm casings arcing skyward in synchronized brass ribbons, amber muzzle bursts, revealing `"GOYAL S MO 9MM"` | `bgm_silence_start=735`, `bgm_resume=755`, `burst_1=762`, `burst_2=796`, `burst_3=830`, `burst_4=864` |

---

## 3. Canonical World Coordinates & Blendkit Alignment

- **Blendkit Glock (`57046a86-0d6b-4253-a105-462afcfe3c26`):** `Box.001` (`14,835` verts, `22` clean mesh islands: frame, slide, barrel, rear sight, magazine, guide rod, trigger, backplate).
- **Native Bounds:** `min = (-0.1152, -0.2159, -0.0008)`, `max = (+0.0846, +0.0741, +0.0342)`, `size = (0.1998, 0.2900, 0.0350) m`.
- **World Alignment Transform:** Uniform scale `0.72×` (`208.8 mm` exact 1:1 Glock 17 length), rotate XYZ Euler `(+90°, -90°, 0°)` (`native -Y → +X muzzle`, `native +X → +Z up`, `native +Z → -Y camera-facing ejection/cutaway side`), shift `(0.0, +0.0130, -0.0465) m` so bore sits cleanly on `(Y = 0, Z = 0)`.
- **Verified Landmarks:**
  - Rear grip tang: `X = -0.0534 m` | Slide backplate: `X = -0.0381 m` | Muzzle: `X = +0.1554 m` (`-0.044 m` slide stroke)
  - Chamber: `X = +0.0365 m` | Ejection port: `(0.0612, -0.0110, +0.0040)` facing camera `-Y`
  - Striker lug: `X = -0.0140 → +0.0180 m, Z = -0.0020 m` | Cruciform trigger bar: `Z = -0.0175 → -0.0230 m`
  - Auto-sear selector block: `(-0.0435, 0.0, -0.0050)` | Laser-etched slide mark `"GOYAL S MO 9MM"`: `(0.0950, -0.0108, -0.0035)`

---

## 4. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **Hero Pistol:** Blendkit `57046a86-0d6b-4253-a105-462afcfe3c26` (22-island Glock pistol).
- **Hero Cartridge:** Blendkit `4f000bdf-e84f-4f94-a880-c105f9ad4560` (multi-part brass casing & copper jacketed bullet, scaled to 9×19 mm Luger silhouette).
- **32-bit `.exr` HDRI:** Poly Haven `machine_shop_02` (`machine_shop_02_4k.exr`, Precision CNC Gunsmith Machine Shop IBL).
- **2K Box-Projected PBR Materials:** `metal_plate` (brushed nitride steel slide, machined internals & workshop fixtures), `concrete_floor_worn_001` (gunsmith bench backdrop & heavy shop floor).
- **QA Hero Frames (`8`):** `(36, 142, 305, 368, 532, 636, 800, 882)`.
