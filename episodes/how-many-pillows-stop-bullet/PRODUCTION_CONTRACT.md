# S3-12 — "How Many Pillows Stop a Bullet?" — Production Contract (V2 Master)

- **Episode Slug:** `how-many-pillows-stop-bullet`
- **Status:** **V2 Plan APPROVED — Ready for Step 1 (V2 VO) → Step 2 (Modal EEVEE Animatic)**
- **Master Plan & Full QA Spec:** [`docs/S312_MASTER_PLAN_V2.md`](../../docs/S312_MASTER_PLAN_V2.md)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** Mode D Cozy Nocturnal Bedroom (`studio_small_09_4k.exr` + warm `2600K` bedside brass lamp vs cool `6500K` bedroom window moonlight + constant nocturnal key/rim on gun so post-flash frames never black out).
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair).
4. **Verified Science:** Yee Yee Life & Edwin Sarkissian live range tests confirm **9mm FMJ** punches through **6 standard pillows** and **bulges/stops inside Pillow #7**.
5. **Hero Money-Shot:** 72-seg optical circular X-ray cutaway filled with real layered cotton batting showing loose cotton snowballing around the spinning 9mm tip → Pillow #7 smooth cloth bulge stopping `~2.5 cm` from hero's nose (300ms exact `0.00000` BGM silence) → `5:55` red digital clock glance → pulling duvet over chin and going right back to sleep (opening pose loop).

## 2. Locked V2 Script (78 words, ~23.2s VO + 1s silent hold = ~24.2s @ 60fps)
1. *"If someone shoots at you in bed, one pillow won't save you."*
2. *"It's mostly air. The bullet goes straight through it, and straight through you."*
3. *"So if you want to save your life, press seven pillows together, with zero gaps."*
4. *"Every layer tears off cotton that snowballs around the bullet's tip, killing its speed…"*
5. *"until pillow seven stretches an inch from your face — and traps it."*
6. *"Still alive, you check the clock… and go right back to sleep."*

## 3. QA1 Failure Log (9 🔴 P0s Targeted in V2 Rebuild)
- **C1/C2:** Beat 6C (`f1245–1335`) 100% black (camera blocked by stack); Beat 4A (`f0564`) camera crashed into Pillow #1.
- **C3:** Beat 3 flying pillows blocked hero head (`f0355–0445`); Beat 4B hand+Pillow occluded 80% of X-ray (`f0775–0835`).
- **F9/F10:** Hands grabbed air (`f0090`) or passed through Pillow #8 (`f1008–1045`).
- **A1/A5:** Mid-air floating flat picture-frame pillows; hollow-tube duvet; frozen pointy clay bulge.
- **L1/M1:** Old boxy M1911 went black post-flash (`f0030/0060`) → replaced with `goyal_zev_glock_master.blend` + constant nocturnal key/rim.
- **V3/V4/V5:** Pitch-black X-ray void + ghost slivers + blue rim leak; pink-ball/paper-strip feathers; concrete bunker walls; mirrored `5:55` clock in Beat 1B; 90° Beat 6A side profile.
