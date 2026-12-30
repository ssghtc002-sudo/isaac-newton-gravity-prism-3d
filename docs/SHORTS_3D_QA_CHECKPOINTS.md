# 3D Animated YouTube Short — Objective QA Checkpoints (76 YES / NO Points)

> **Reviewer Law:** Answer strictly **YES / NO + frame number + 1-line fix**. No vague 1–10 opinions.
> **Pass Law:** Any **🔴 P0 = NO** → instant REJECT. Any **🟡 P1 = NO** → fix & re-QA. **APPROVED** only at `0 × P0` and `0 × P1`.
> **Full-Video Coverage (V7):** Mandatory **100%-frame 5-second chunk QA** (`scripts/qa_full_video_5s.py`) inspecting EVERY 5-second contact sheet + peak PNGs from the live CloudFront MP4 (after cache invalidation), catching inclusive last-frame pops (`f=TOTAL_FRAMES`), macro light wash, and close-up recoil clipping.

## 1. Direction & Storytelling (D1–D8)
- **D1 (🔴 P0):** Action starts live on Frame 1 (no empty intro/logo)?
- **D2 (🔴 P0):** Every VO line has matching on-screen action (story reads on mute)?
- **D3 (🟡 P1):** Entire short stays in one continuous 3D world (no void teleports)?
- **D4 (🟡 P1):** Visual change / cut every 1.5–4s?
- **D5 (🟡 P1):** Mid-video pivot (rewind / stack) reads unmistakably?
- **D6 (🟡 P1):** Zero dead tail (`<= 1.5s`) after payoff?
- **D7 (⚪ P2):** Ending pose/frame loops cleanly back to opening?
- **D8 (🟡 P1):** Zero floating 3D plaques / 2D watermarks; `GOYAL S MO` physically in-world only?

## 2. Camera & Framing (C1–C10)
- **C1 (🔴 P0):** Zero pitch-black / blank / solid-color frames?
- **C2 (🔴 P0):** Camera never clips inside any mesh (pillow, wall, head)?
- **C3 (🔴 P0):** Hero (face/gun/bullet) never >30% occluded by unintended foreground?
- **C4 (🔴 P0):** Hero unclipped inside frame (`|NDC X| <= 0.86`, including headshot recoil close-ups)?
- **C5 (🔴 P0):** Face/hero stays clear above subtitle zone (bottom ~25% clean)?
- **C6 (🟡 P1):** Head crown unclipped (`NDC Y <= 0.88`)?
- **C7 (🟡 P1):** Bullet-Cam centers bullet cleanly (never tiny in corner; `0` cut-blur smear)?
- **C8 (🟡 P1):** Clean DoF separation (sharp hero, soft bokeh BG)?
- **C9 (⚪ P2):** Motion blur active on fast projectiles/debris (`motion_blur_position='START'` on impact cuts)?
- **C10 (⚪ P2):** Shot variety across beats (macro, 3/4, wide, low-angle)?

## 3. Character — Face, Eyes, Hair, Clothes (F1–F10)
- **F1 (🔴 P0):** Jet-black velvet pupils (never milky/grey)?
- **F2 (🟡 P1):** Subtle off-center 10:30 pinpoint eye catchlight visible?
- **F3 (🟡 P1):** Eyes clearly visible in hero beats (no 90° profile hiding expression)?
- **F4 (🟡 P1):** Warm natural skin with SSS (never wax/grey/plastic)?
- **F5 (🟡 P1):** Hair shows strand breakup & realistic sheen (no solid pitch-black helmet)?
- **F6 (🟡 P1):** Smooth hairline & tapered sideburns (no jagged stubs)?
- **F7 (🟡 P1):** Hybrid collar hugs rear neck (no rear shark-fin or black shoulder void)?
- **F8 (🟡 P1):** Natural fabric folds & fit (never painted-on wetsuit sleeves)?
- **F9 (🔴 P0):** Zero hand/arm/finger pass-through into props?
- **F10 (🔴 P0):** Gripping hands make real contact with held objects (no air-grabbing)?

## 4. Expressions & Acting (E1–E6)
- **E1 (🔴 P0):** Distinct facial expression shift per emotional beat (fear → shock → relief → climax)?
- **E2 (🟡 P1):** No shot statue-frozen >2s (breathing, blink, micro-motion)?
- **E3 (⚪ P2):** Natural somatic blinks (3–5f every 3–5s)?
- **E4 (🟡 P1):** Physical flinch/recoil on danger/impact (centered straight-back recoil in headshot close-ups)?
- **E5 (🟡 P1):** Smiles keep irises clear (no FACS lower-lid cover)?
- **E6 (⚪ P2):** Shoulders/arms reinforce facial acting?

## 5. Animation & Physics (A1–A8)
- **A1 (🔴 P0):** Zero unsupported mid-air floating props (unless actively thrown/falling)?
- **A2 (🟡 P1):** Live gun cycle visible (trigger → hammer/slide recoil → brass eject → fireball)?
- **A3 (🔴 P0):** Bullet path straight, continuous, physically aligned (`<= 1mm` Act-1 ray error)?
- **A4 (🟡 P1):** Physical impact reaction (3D see-through forehead hole, tear, bulge, dent — never clean pass-through)?
- **A5 (🟡 P1):** Soft goods (pillows, duvet, cloth) look plush and deform organically?
- **A6 (🟡 P1):** Rewind visibly plays in reverse (coaxial shimmer/trails clear)?
- **A7 (🟡 P1):** Smooth ease-in/out motion & ZERO inclusive last-frame (`f=TOTAL_FRAMES`) visibility pops?
- **A8 (⚪ P2):** Zero stray sparks/debris left in frustum post-muzzle?

## 6. Lighting (L1–L6)
- **L1 (🔴 P0):** Hero stays properly lit across entire shot (never blacks out post-flash or whites out on headshot)?
- **L2 (🟡 P1):** Consistent color-contrast mood (e.g., warm lamp vs cool moonlight)?
- **L3 (🟡 P1):** Clean rim separation between hero and backdrop?
- **L4 (🟡 P1):** Zero blown-out white specular bar glitches or `+4 EV` macro cutaway light wash (`1.6–2.4W` cavity lights)?
- **L5 (⚪ P2):** Real 4K `.exr` HDRI reflections on metal, glass, eyes?
- **L6 (⚪ P2):** Soft, directionally consistent shadows?

## 7. Environment, Materials & Props (M1–M7)
- **M1 (🔴 P0):** Hero props real sculpted quality (reuse `assets/goyal_zev_glock_master.blend`, zero boxy `bmesh` toys)?
- **M2 (🟡 P1):** Real 2K/4K PBR textures on all hero surfaces (weave, wood, metal)?
- **M3 (🟡 P1):** Setting instantly recognizable (cozy bedroom plaster, never concrete bunker)?
- **M4 (🟡 P1):** Zero faceted/jagged/open-hole meshes?
- **M5 (🟡 P1):** In-world text/numbers (`5:55`, `GOYAL S MO`) properly oriented (never mirrored)?
- **M6 (⚪ P2):** Realistic window night-sky/exterior depth (never flat MS-Paint blue)?
- **M7 (⚪ P2):** Background supports hero without visual clutter?

## 8. VFX — Fire, Smoke, Cutaways, Particles (V1–V6)
- **V1 (🟡 P1):** Amber-gold feathered AgX fireball (zero cream whiteout / hard lava-potato)?
- **V2 (🟡 P1):** Fire anchored flush to muzzle crown & unclipped by frame edge?
- **V3 (🔴 P0):** Cutaway / CNC teardown interior filled with real solid material (steel/PCBs/NiMH/cotton — NEVER black void or muddy X-ray)?
- **V4 (🟡 P1):** Zero vertical ghost mesh slivers or bezel leaks in cutaways?
- **V5 (🟡 P1):** Particles read realistically (solid shards, barbed down feathers, fibrous cotton — zero pink spheres/paper strips)?
- **V6 (⚪ P2):** Smoke soft, feathered, translucent (incl. curling forehead smoke wisps)?

## 9. Audio — VO, SFX, BGM (S1–S10)
- **S1 (🔴 P0):** VO cleanly `>= +6 dB` above SFX/BGM during speech?
- **S2 (🔴 P0):** `-14.0 ± 0.15 LUFS`, True Peak `<= -1.65 dBTP`?
- **S3 (🔴 P0):** Every SFX locked `±1 frame` (`16 ms`) to visual peak?
- **S4 (🟡 P1):** 100% real recorded CC0 Foley (`audit_sfx_script()` = 0 synth violations)?
- **S5 (🟡 P1):** Commercial YouTube-safe Pro BGM (`src/studio_pro_bgm.py` Mixkit tracks — no cheap synth/GM MIDI pads)?
- **S6 (🟡 P1):** Exact `250–400 ms` digital silence (`0.00000`) at climax?
- **S7 (🟡 P1):** First `0.48s` speech-free for `0ms`-attack gunshot?
- **S8 (🔴 P0):** Zero clipped/stuttered/cut words in VO?
- **S9 (⚪ P2):** BGM arc fits emotion (tension → payoff)?
- **S10 (🔴 P0):** Zero background room-tone noise/hiss (`0.00000` silence floor between cues) & clean tail fade?

## 10. Subtitles & Delivery (T1–T5)
- **T1 (🟡 P1):** `1–4` word single-line chunks?
- **T2 (🟡 P1):** Natural sentence case (no ALL-CAPS), white `#FFFFFF` + black outline, no boxes?
- **T3 (🔴 P0):** Pixel-locked `Y = 1470–1540 px` (`1080×1920`), zero hero overlap?
- **T4 (🟡 P1):** Waveform-locked word sync?
- **T5 (🔴 P0):** 9:16 final MP4, `48 kHz AAC 320k`, verified CloudFront `HTTP 206` playback?
