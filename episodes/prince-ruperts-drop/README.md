# Prince Rupert's Drop — Why a Glass Teardrop Shatters a Bullet (4K 60fps)

> **"A Bullet Shatters Against This Glass — Until You Flick Its Tail"**
> Built with **Blender 5.3.0 Cycles OPTIX + AgX**, **`blender-cinema-animation` (V17.2)**, native `Principled BSDF` **Dispersion** glass, Poly Haven `.exr`/PBR & Blendkit CC0 assets, and **V7.5 Turbo Direct Native 4K (`2160×3840 @ 60 fps`, `1800` frames / `30.0s`, `AAC 320k @ 48 kHz`)**.

## Verified Science (Purdue University / Hillar Aben 2017)
- **Surface Compressive Armor**: `400–700 MPa` (`~100,000 PSI`), outer skin thickness `~10%` of head diameter — suppresses Hertzian cone cracks and deflects surface micro-cracks sideways.
- **Interior Tensile Core**: `300–400 MPa` locked in tension during rapid cold-water quenching of `~1,100°C` molten glass.
- **Mach-5 Catastrophic Disintegration**: Pinching the hair-thin tail lets cracks enter the tension core, accelerating and bifurcating at `1,450–1,900 m/s` (`~4,000 mph` / `Mach 5`).

## 6-Beat Production Table (`1800` Frames @ `60 fps` = `30.0s`)

| Beat | Subshots | Frames | Time | Visual & Animation Action |
|---:|---|---|---|---|
| **1** | `1A / 1B / 1C` | `1–300` | `0.0–5.0s` | Macro Mute Test bullet approach → copper bullet shatters into 26 Voronoi shards on unscratched crystal head → whip-cut to steel Pliers closing on tail tip |
| **2** | `2A / 2B` | `301–600` | `5.0–10.0s` | Stage 2 (`+40m`): Brass Blowtorch melts `1,100°C` glass into Lab Beaker cold water; outer sapphire skin freezes first while glowing core shrinks inward |
| **3** | `3A / 3B` | `601–900` | `10.0–15.0s` | Polariscope laminated cutaway (`10%` cyan `100,000 PSI` compressive armor vs crimson tension core + pulsing 3D vectors) → replay bullet crack deflecting sideways |
| **4** | `4A / 4B` | `901–1200` | `15.0–20.0s` | Macro slide down tapered tail fuse → Blendkit Pliers snap tip at `f=1145` with cyan-white micro-flash |
| **5** | `5A / 5B` | `1201–1530` | `20.0–25.5s` | Tracking ride along Mach-5 (`4,000 mph`) fracture wavefront (`367 ms` BGM silence `f=1332..1354`) → 38-shard Voronoi glass detonation + 120 crystal powder grains |
| **6** | `6A / 6B` | `1531–1800` | `25.5–30.0s` | Rising reveal of settled crystal powder & fresh intact drop → `84f` seamless whip-pan loop locking back to `f=1` (`loop_err = 0.0`) |

## Master Specs
- **Video**: `2160×3840` (9:16 Direct Native 4K, `scale=200%`), `60 fps`, `1800` frames (`30.0s`), `H.264 High@L5.2 CRF 15`, `yuv420p`, `+faststart`
- **Audio**: `48 kHz` stereo, **`-14.04 LUFS`**, true peak **`-1.69 dBFS`**, `AAC 320k`, `en-US-BrianNeural`, 3-layer `EV`-synced Foley, 3-act BGM with `367 ms` climax mute
- **Subtitles**: Pixel-locked `Y=1504 px` (`NDC Y = -0.567`), `DejaVuSans-Bold 62`, sentence case, 1–4 words/cue, drops `1.35s` early on silent loop

## Local QA & Cloud Render Commands
```bash
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/prince-ruperts-drop/src
python3 episodes/prince-ruperts-drop/src/verify_framing.py
python3 episodes/prince-ruperts-drop/audio/generate_audio.py --rebuild-all
modal run episodes/prince-ruperts-drop/render_on_modal.py --qa-strip
modal run episodes/prince-ruperts-drop/render_on_modal.py --workers 10 --samples 12 --scale 200 --out prince_ruperts_drop_4k.mp4
```
