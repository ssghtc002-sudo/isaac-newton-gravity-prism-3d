# Your Skin Sheds Every 30 Days — So Why Is a Tattoo Permanent? (`tattoo-macrophage-war`)

3D biological & optical macro science short rendered in **Blender 5.3.0 Cycles (OPTIX + GPU OIDN + AgX)** at **Direct Native 4K (`2160×3840 @ 60 fps`, `1800` frames / `30.0 s`, 9:16 vertical, `High@L5.2`, `AAC 320k @ 48 kHz`)**.

## Verified Science
- **Epidermal Shedding vs. Dermal Lock**: The outer epidermis (`~0.05–0.15 mm`) flakes off and replaces itself every ~28–30 days; tattoo needles deposit pigment boulders (`~0.05–5 µm` agglomerates) deeper inside the stable **dermis** (`~1.0–2.0 mm`).
- **Capture–Release–Recapture Relay (Henri & Malissen, *J. Exp. Med.* 2018)**: Dermal **macrophages** engulf ink boulders too large to digest. When an ink-laden macrophage dies, neighboring macrophages immediately recapture the released ink in the exact same spot.
- **Picosecond Laser Removal (`1064 nm`)**: Ultra-short photoacoustic pulses pass through translucent skin and shatter ink boulders into `< 0.1 µm` micro-fragments small enough for macrophages to flush into lymphatic drainage vessels.

## 6-Beat Production Breakdown (`1800` Frames @ `60 fps`)

| Beat | Frames | Time | Visual Action | Camera & Lighting |
|---:|---:|---:|---|---|
| **1 (`1A/1B/1C`)** | `1–300` | `0.0–5.0s` | Real Printables `488968` tattoo grip + 7-needle cluster punching `1.5 mm` into 3-layer SSS skin cutaway; deep obsidian ink blooms inside collagen dermis. | Mode B Clinical (`hospital_room_2` `.exr`), `44–46mm f/8.0`, macro push-in -> cutaway orbit. |
| **2 (`2A/2B`)** | `301–600` | `5.0–10.0s` | 36 hexagonal dead epidermal flakes curl and shed away carrying surface ink off-screen while deep dermal ink stays locked below. | Tracking pan -> cutaway orbit, `44–46mm f/8.0`. |
| **3 (`3A/3B`)** | `601–900` | `10.0–15.0s` | Stage 2 (`+40 m`) backlit dermal cavern: translucent turquoise-cyan macrophage `M1` glides in, stretches pseudopods, and engulfs the giant obsidian boulder—then stalls. | Backlit biological macro SSS, `46mm f/8.0`. |
| **4 (`4A/4B`)** | `901–1200` | `15.0–20.0s` | `M1` ages pale lavender, blebs, and bursts open (`f=1035`) releasing the boulder; fresh luminous cyan `M2` lunges in (`f=1055–1140`) and recaptures the exact same ink. | Orbit -> lunge push-in, `46mm f/8.0`. |
| **5 (`5A/5B`)** | `1201–1530` | `20.0–25.5s` | **Money-Shot**: Blendkit laser handpiece fires a straight `1064 nm` ruby-gold picosecond pulse (`f=1338`) through the epidermal roof -> **36-shard Voronoi shatter (`f=1348`)** + shockwave ring + `400 ms` BGM silence. | Tilt-down -> continuous shatter pull-back (`42->38mm f/7.1->6.3`), spring recoil shake. |
| **6 (`6A/6B`)** | `1531–1800` | `25.5–30.0s` | `M2` sweeps tiny obsidian dust into the glowing translucent lymphatic drainage vessel (`f=1545–1716`), then cuts to Stage 1 for a seamless C² loop (`loop_err = 0.0`). | Tracking reveal -> whip-pan loop (`42->46mm`). |

## Real Assets & Technical Specs
- **3D & PBR Sources (`src/cc0_assets.py`)**: Poly Haven `hospital_room_2` 32-bit `.exr` HDRI, `leather_red_02` pore normal/roughness PBR, `metal_plate` PBR; Printables CAD `488968` tattoo cartridge grip; Blendkit `86116550-5fbb-4891-b3a2-34323383250b` laser cutter nozzle.
- **Audio & Subtitles**: `en-US-BrianNeural` 88-word broadcast voiceover (`-14.02 LUFS`, `-1.71 dBFS` true peak), D Minor 122 BPM electronic BGM with exact `400 ms` digital silence climax mute (`22.10–22.50s`), 3-layer synced Foley, pixel-locked `@zackdfilms` sentence-case `subtitles.ass` (`Y=1504 px`, `DejaVuSans-Bold 62`, drops `1.45 s` early).
- **Modal Turbo Render**: `10 × RTX-PRO-6000/L40S` (`scaledown_window=15`, OPTIX + GPU OIDN) for Direct Native 4K; `L40S/L4` for 60-frame HD QA strips.

## Commands
```bash
python3 episodes/tattoo-macrophage-war/src/verify_framing.py
python3 episodes/tattoo-macrophage-war/audio/generate_audio.py --rebuild-all
gh workflow run render-episode-4k.yml -f episode=tattoo-macrophage-war -f qa_frames=strip -f workers=10 -f samples=16
gh workflow run render-episode-4k.yml -f episode=tattoo-macrophage-war -f workers=10 -f samples=12 -f scale=200 -f upscale_4k=true
```
