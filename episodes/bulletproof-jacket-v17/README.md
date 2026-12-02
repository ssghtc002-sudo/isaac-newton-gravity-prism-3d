# Episode — How 1 Inch of Armor Stops an AK-47 Bullet (`bulletproof-jacket-v17`)

- **Runtime & Format:** `38.0 s` (`2,280` frames @ `60 fps` Direct Native 4K `2160×3840`, `scale=200%`; `720p 30fps` QA Draft Preview = `1,140` frames, `724×1286`, `10 spp`)
- **V17 Real-Asset Engine:** `Blender 5.3.0` Cycles `OPTIX`/`CUDA` + GPU `OIDN`, `16-bit PNG` + scene-referred linear `AgX` optical `Fog Glow` & 6-blade bokeh (`src/studio_compositor.py`), real Blendkit PKO Studio 4K Rigify characters (`b176584e`, `cd70a399`), Blendkit `AK-47` (`2fc872a8`), `9mm` (`4f000bdf`), `Chef Knife` (`9382faab`), NIH HuBMAP HRA Male Heart (`3d-vh-m-heart`), Z-Anatomy Thoracic Ribcage/Sternum, Poly Haven 32-bit `.exr` HDRIs + 2K PBR maps, and baked `studio_physics` `36`-shard Voronoi shatter.
- **Audio Master:** `48 kHz` stereo, Native US `en-US-BrianNeural` (`115` words, `~3.11 wps`), hybrid CC0/PD acoustic gunshots + 3-layer Hollywood Foley synced `±1f`, bespoke F-minor 3-act score with **`350 ms` climax silence (`f=1183..1204`)**, `-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`, `AAC 320 kbps @ 48 kHz`.
- **Subtitles:** Pixel-locked `@zackdfilms` Natural Sentence Case (`Y = 1504 px` / `NDC Y = -0.567`), `1–4` word single-line chunks, `#FFFFFF` + `#000000` outline, zero background box, zero floating 3D text plaques.

## 6-Beat Storyboard (`1..2280` @ `60 fps`)

| Beat | Frames | Time (`s`) | Lighting & Stage | Visual Action |
|---|---|---|---|---|
| **1 (1A–1C)** | `1..300` | `0.00–5.00` | Stage 1 — Mode C Golden-Hour Proving Range (`sunset_in_the_chalk_quarry.exr`) | AK-47 muzzle blast (`f=28`) -> Hero Defender bracing -> bullet kisses Cordura (`f=204`) as circular X-Ray Peephole reveals real HRA beating heart & ribs `25 mm` behind vest |
| **2 (2A–2B)** | `301..750` | `5.00–12.50` | Stage 2 — Mode A/D Living-Chest Studio (`studio_small_09.exr`) | Bullet-POV tears Cordura into `8 mm` Boron-Carbide plate -> `36`-shard Voronoi shatter (`f=498`) flattens sharp tip like a penny on train tracks |
| **3 (3A–3B)** | `751..1182` | `12.50–19.70` | Stage 2 — 3-Plane Golden Weave Macro | Flattened coin slams `30`-ply Golden Kevlar (`260` 3D splines); `8,000 m/s` golden shockwaves race sideways as Kevlar + UHMWPE catch & kill spin (`3,000 -> 0 RPM`) |
| **4 (4A–4B)** | `1183..1608` | `19.70–26.80` | Stage 2 — Side Thoracic X-Ray (**`350 ms` BGM Mute `f=1183..1204`**) | Sledgehammer backface bulge surges toward Z-Anatomy ribs & HRA heart -> Trauma Foam + 3D Hex Mesh spreads shock into wide safe cyan wave capped at `38 mm` (`< 44 mm` limit) |
| **5 (5A–5B)** | `1609..2040` | `26.80–34.00` | Stage 2 — Ultra-Macro Weave Paradox | Ceramic plate lifts -> blunt `9mm` pistol round stops dead in soft Kevlar -> razor Blendkit Chef Knife parts two golden threads & glides cleanly through |
| **6 (6A–6B)** | `2041..2280` | `34.00–38.00` | Stage 1 — Mode C Golden-Hour Payoff | `1.0x` real-speed snap: Defender absorbs chest jolt, plucks smoking flat copper slug (`f=2115`), smirks & flicks it (`f=2190`) -> whip-pan seamless match back to Frame 1 (`0.000 mm`) |

## Build Audio & Render on Modal

```bash
# 1. Build 48 kHz stereo master_audio.wav & synced pixel-locked subtitles.ass
python3 episodes/bulletproof-jacket-v17/audio/generate_audio.py --rebuild-all

# 2. Fast 720p 30fps QA Draft Preview on Modal
gh workflow run render-episode-4k.yml -f episode=bulletproof-jacket-v17 -f workers=10 -f draft_preview=true

# 3. Direct Native 4K 60fps Master Release on Modal
gh workflow run render-episode-4k.yml -f episode=bulletproof-jacket-v17 -f workers=10 -f samples=16 -f upscale_4k=true
```
