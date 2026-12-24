# S3-12 "How Many Pillows Stop a Bullet?" — Locked Master Plan v2 & Cross-Chat Handoff

> **Status:** Plan APPROVED by user (2026-12-24). Ready to execute **Step 1 (New V2 VO + Subtitles)** → **Step 2 (Modal EEVEE Animatic)** immediately when user says `"start"`.
> **Checklists:** [SHORTS_SCRIPT_CHECKLIST.md](SHORTS_SCRIPT_CHECKLIST.md) (15/15) · [SHORTS_3D_QA_CHECKPOINTS.md](SHORTS_3D_QA_CHECKPOINTS.md) (76 points)
> **Asset Bank:** [README_ASSET_BANK.md](../assets/README_ASSET_BANK.md) · `src/asset_bank.py`

## 1. Locked V2 Script (78 words, ~23.2s VO + 1s silent hold = ~24.2s @ 60fps)
**Verified Science:** Real range tests (Yee Yee Life & Edwin Sarkissian) prove a **9mm FMJ** punches through **6 standard pillows** and **bulges/stops inside the 7th pillow**.
**Locked Hero Gun:** Permanent reusable **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** (`assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock`).
**Locked Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair).

1. *"If someone shoots at you in bed, one pillow won't save you."* (12w) — Hero sleeping; ZEV Glock fires live Frame 1.
2. *"It's mostly air. The bullet goes straight through it, and straight through you."* (13w) — 9mm tears through 1 plush pillow & passes head (PG-13 shock ring + recoil).
3. *"So if you want to save your life, press seven pillows together, with zero gaps."* (15w) — Coaxial rewind → 7 plush pillows stacked tight & grounded on bed/lap.
4. *"Every layer tears off cotton that snowballs around the bullet's tip, killing its speed…"* (14w) — Circular macro X-ray filled with real cotton batting + growing 3D fibrous snowball.
5. *"until pillow seven stretches an inch from your face — and traps it."* (12w) — Smooth rounded cloth bulge stops ~2.5 cm from nose (300ms exact BGM silence).
6. *"Still alive, you check the clock… and go right back to sleep."* (12w) — Front-3/4 stunned stare → `5:55` glowing red digital clock → pulls navy duvet over chin & sleeps (opening pose loop).

## 2. QA1 Lessons Logged (9 🔴 P0 Bugs Fixed in V2 Rebuild)
QA1 (`45` frames on Modal, `3.5–4.0/10` visual avg) was REJECTED due to:
- **C1/C2:** Beat 6C (`f1245–1335`) 100% pitch-black (camera stuck inside pillow stack) & Beat 4A (`f0564`) camera crashed into Pillow #1.
- **C3:** Beat 3 (`f0355–0445`) flying pillows swept across camera decapitating hero; Beat 4B (`f0775–0835`) hand + Pillow #8 blocked 80% of X-ray portal.
- **F9/F10:** Hands grabbed empty air (`f0090`) or skewered straight through Pillow #8 (`f1008–1045`).
- **A1/A5:** Pillows floated unsupported mid-air & looked like flat picture frames; duvet looked like 2 hollow pipes; Beat 5 bulge was a frozen pointy clay cone.
- **L1/M1:** Old M1911 was boxy `bmesh` floating in mid-air and went pitch-black post-flash (`f0030/0060`) → **replaced with `goyal_zev_glock_master.blend` + constant nocturnal key/rim + smoke**.
- **V3/V4/V5:** X-ray interior was pitch-black void with ghost vertical slivers + blue rim leak; feathers were pink spheres & plastic paper strips; walls looked like concrete bunker; `5:55` clock mirrored in Beat 1B; Beat 6A stuck in 90° profile.

## 3. Execution Order (Animatic-First + Dual Modal QA)
1. **New V2 Audio (`audio/`):** Generate `en-US-BrianNeural` VO from locked 78-word script, extract word timestamps into `src/p12_contract.py` (SSOT), generate 26+ real CC0 Foley hits (`0` synth), FluidSynth orchestral BGM (300ms exact `0.00000` silence at Pillow #7 stop), `-14.0 LUFS`, `VO >= +6 dB`, 1–4 word subtitles.
2. **Animatic Pass (Modal GPU EEVEE, Full-HD 30fps):** Grey-shader scene + real camera + grounded 7-pillow choreography + new VO → render 720-frame EEVEE Full-HD 30fps clip on Modal (~2–4 min, test 1 EEVEE frame first; fallback Cycles if EGL unavailable). **Deliver CloudFront link for user timing/camera approval BEFORE look-dev!**
3. **6-Agent Parallel Look-Dev Wave:**
   - Agent 1: `p12_contract.py` (7 pillows, VO-locked frames) + `verify_framing_p12.py` (raycast-clear cameras).
   - Agent 2: Cozy bedroom env (warm matte plaster, night window depth, draped soft cloth duvet, 2K PBR, un-mirrored `5:55` clock).
   - Agent 3: Load `goyal_zev_glock_master.blend` via `src/asset_bank.py` + shooter hand/gloved grip + constant nocturnal key/rim + AgX amber-gold muzzle fireball & chamber smoke.
   - Agent 4: 7 thick plush tufted pillows (2K cotton weave, grounded on bed/lap, rounded radial-creased `#7` bulge stopping 2.5 cm from nose + scorched smoking dent).
   - Agent 5: Real cotton-batting X-ray cutaway (zero void, zero ghost slivers/blue leak), 3D fibrous snowball, barbed alpha down feathers, coaxial cyan rewind, PG-13 shock ring.
   - Agent 6: `goyal_hero_master.blend` acting (hands gripping outer pillow edges with zero pass-through, dynamic flinch, front-3/4 stunned stare, smooth rear collar, loose pajama folds, natural hair sheen).
4. **Dual Multi-Agent QA (Modal `<= 10` GPUs, `qa_log.json`):**
   - **Pre-Gates (0 GPU):** `compileall`, `audit_animation_scene.py` (`<=350L`), `verify_framing`, 0.8s local raycast probe, audio audit.
   - **Look QA (4 Modal GPUs):** **71 Full-HD Cycles stills** (`16 spp` OptiX: 48 every-0.5s + ~20 action peaks + 3 subtitle burn-ins) → 17 PNG-only Vision agents (each with 1 reference 10/10 frame + `SHORTS_3D_QA_CHECKPOINTS.md` YES/NO table).
   - **Motion QA (6 Modal GPUs):** **720-frame Full-HD EEVEE 30fps** + auto-checks (black/freeze/pop/sync/loudness) + 2 motion-strip Vision agents + CloudFront mp4 preview for user.
   - **Loop:** 0.8s local probe → fix failing frames only → re-QA until **0 × P0 & 0 × P1 (`APPROVED`)**.
5. **Final Delivery (AWS SageMaker `KeepAlive=0`, max 4 GPUs):** 720p30 (~6–9 min) → user approval → Direct Native 4K60 (`2160×3840 @ 60fps`, ~65–75 min) → CloudFront CDN URL card.
