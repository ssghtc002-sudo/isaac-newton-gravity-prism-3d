# Episode — How 1 Inch of Armor Stops an AK-47 Bullet (`bulletproof-jacket-v17`, V17.2 Director's Cut)

- **Runtime & Format:** `39.0 s` (`2,340` frames @ `60 fps` Direct Native 4K `2160×3840`, `scale=200%`; Fast QA `480p 30fps` = `1,170` frames, `480×854`, `8 spp`; Draft `720p 30fps` = `1,170` frames, `724×1286`, `10 spp`)
- **V17.2 Real-Asset Engine:** `Blender 5.3.0` Cycles `OPTIX`/`CUDA` + GPU `OIDN`, `16-bit PNG` + scene-referred linear `AgX` optical `Fog Glow` & 6-blade bokeh (`src/studio_compositor.py`), real Blendkit PKO Studio 4K Rigify characters (`b176584e`, `cd70a399`), Blendkit `AK-47` (`2fc872a8`), `9mm` (`4f000bdf`), `Chef Knife` (`9382faab`), **Photoreal Blendkit Sculpted Anatomical Heart (`652dce3c`, 18.9k faces with 4K coronary veins, red arteries, aortic arch & wet pericardium Clearcoat + SSS)**, Z-Anatomy clean skeletal Ribcage/Sternum, Poly Haven 32-bit `.exr` HDRIs + 2K PBR maps, and baked `studio_physics` `36`-shard Voronoi shatter.
- **Audio Master:** `48 kHz` stereo, Native US `en-US-BrianNeural` (`121` words, `~3.10 wps`), hybrid CC0/PD acoustic gunshots + 3-layer Hollywood Foley synced `±1f` (incl. Beat 2 hydraulic 5-layer fan-out & snap-shut `CLACK!`), bespoke F-minor 3-act score with **`350 ms` climax silence (`f=1231..1252`)**, `-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`, `AAC 320 kbps @ 48 kHz`.
- **Subtitles:** Pixel-locked `@zackdfilms` Natural Sentence Case (`Y = 1504 px` / `NDC Y = -0.567`), `1–4` word single-line chunks, `#FFFFFF` + `#000000` outline, zero background box.

## 6-Beat Storyboard (`1..2340` @ `60 fps`)

| Beat | Frames | Time (`s`) | Lighting & Stage | Visual Action |
|---|---|---|---|---|
| **1 (1A–1C)** | `1..330` | `0.00–5.50` | Stage 1 — Mode C Golden-Hour Proving Range (`sunset_in_the_chalk_quarry.exr`) | AK-47 muzzle blast (`f=20`) -> **EPIC 3.3s Hollywood slow-mo bullet-tracking orbit ride (`f=61..258`) with 6 pulsing cyan-gold Mach shock rings + slipstream wake** -> chest X-Ray Peephole reveals photoreal beating heart |
| **2 (2A–2B)** | `331..780` | `5.50–13.00` | Stage 2 — Mode A/D Living-Chest Studio (`studio_small_09.exr`) | **3D Exploded 5-Layer Showcase FIRST:** all 5 armor layers glide apart with highlight pulses & crisp top obsidian labels (`1. CORDURA SHELL` .. `5. TRAUMA FOAM`), then **SNAP SHUT (`f=728..760`)** right before impact! |
| **3 (3A–3B)** | `781..1230` | `13.00–20.50` | Stage 2 — Front-3/4 Ballistic Macro | Supersonic `7.62mm` rips Cordura (`f=815`), shatters `36` beveled Boron-Carbide Voronoi shards (`f=865`), flattens like a penny -> `30`-ply Golden Kevlar (`260` 3D splines) catches & kills spin (`3,000 -> 0 RPM`) |
| **4 (4A–4B)** | `1231..1650` | `20.50–27.50` | Stage 2 — Side Thoracic X-Ray (**`350 ms` BGM Mute `f=1231..1252`**) | Sledgehammer backface bulge surges toward Z-Anatomy ribs & wet photoreal Blendkit heart -> Trauma Foam spreads red shock into safe wide cyan wave under `44 mm` limit |
| **5 (5A–5B)** | `1651..2088` | `27.50–34.80` | Stage 2 — Ultra-Macro Weave Paradox | Ceramic plate lifts -> blunt `9mm` pistol round stops dead in soft Kevlar -> razor Blendkit Chef Knife parts two golden threads & glides cleanly through |
| **6 (6A–6B)** | `2089..2340` | `34.80–39.00` | Stage 1 — Mode C Golden-Hour Payoff | `1.0x` real-speed snap: Defender absorbs chest jolt, plucks smoking flat copper slug (`f=2165`), smirks & flicks it (`f=2245`) -> whip-pan seamless match back to Frame 1 (`loop_err = 1.1e-16`) |

## Build Audio & Render on Modal

```bash
# 1. Build 48 kHz stereo master_audio.wav & synced pixel-locked subtitles.ass
python3 episodes/bulletproof-jacket-v17/audio/generate_audio.py --rebuild-all

# 2. Fast 480p 30fps QA Render on Modal (~2-3 min)
gh workflow run render-episode-4k.yml -f episode=bulletproof-jacket-v17 -f workers=10 -f fast_480p=true

# 3. Direct Native 4K 60fps Master Release on Modal
gh workflow run render-episode-4k.yml -f episode=bulletproof-jacket-v17 -f workers=10 -f samples=16 -f upscale_4k=true
```
