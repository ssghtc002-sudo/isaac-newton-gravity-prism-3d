# Backyard Nuclear Plant — How a Hole in Your Yard Becomes a Nuclear Power Plant

**Format:** `9:16` Vertical — Direct Full HD (`1080×1920`, `scale=100%`) & optional Direct Native 4K (`2160×3840`, `scale=200%`) @ **`60 fps`** (`900 frames`, `15.00 s`)  
**Pipeline:** Blender **`5.3.0`** Cycles `OPTIX` + GPU `OIDN`, 16-bit PNG intermediate frames, scene-referred `AgX - Punchy` compositor (`Fog Glow` halation, zero duplicate FFmpeg bloom), persistent Modal Volume (`studio-cc0-volume`)  
**Lighting Mode:** **Mode C — Bright Sunny Suburban Daylight** (`autumn_field_puresky` 32-bit `.exr` HDRI + crisp `0.85°` sun) contrasted with reactor thermal glow & electric-blue **Cherenkov radiation** (`#148BFF`)  
**Audio Master:** `48000 Hz` Stereo, `-14.0 LUFS` integrated, `<= -1.5 dBFS` true peak (`AAC 320 kbps @ 48 kHz` in final MP4)  
**Subtitles:** Pixel-locked sentence-case single-line chunks (`subtitles/subtitles.ass`, `DejaVuSans-Bold.ttf`, `Y ≈ 1502 px` / `NDC Y = -0.562`)

---

## 6-Beat Production Breakdown (`900` Frames @ `60 fps`)

| Beat | Frames (`60 fps`) | Time (`s`) | Visual & Physics Action | Key Foley / Audio Sync (`EV`) |
| :--- | :--- | :--- | :--- | :--- |
| **1A — Core Drop** | `1..90` | `0.00–1.50s` | Excavated suburban backyard pit cutaway; glowing uranium reactor core with plunging control rods | Sub-bass reactor thrum + heavy metallic rod lock (`f=68`) |
| **1B — Two Loops** | `91..195` | `1.50–3.25s` | Cutaway U-tube steam generator boiling sealed secondary water loop into a spinning turbine | Pressurized water boil + rising turbine spin-up (`f=105`) |
| **1C — Dome Seal** | `196..345` | `3.25–5.75s` | Pipe flange vapor burst cut off as a massive 4-ft thick concrete containment dome drops and seals | Steam burst (`f=200`), `300 ms` BGM mute (`f=264..284`), concrete dome slam (`f=278`) |
| **2 — Cherenkov Pool** | `346..525` | `5.75–8.75s` | Deep glass-cutaway spent-fuel pool; submerged fuel assembly rack erupts in luminous electric-blue Cherenkov glow | Deep water submerge + crystalline Cherenkov harmonic hum (`f=420`) |
| **3A/3B — Tower & Gnome** | `526..735` | `8.75–12.25s` | Hyperbolic cooling tower rises venting clean white steam (`526..630`) → macro cut to CC0 `garden_gnome` holding a fingertip UO₂ pellet beside a heap of coal (`631..735`) | Massive concrete rise (`f=528`), steam plume whoosh (`f=592`), pellet sparkle glint (`f=665`) |
| **4 — Town Grid Finale** | `736..900` | `12.25–15.00s` | Rising crane pullback as yard fence & transmission pylon rise and golden power pulses light up the entire suburban neighborhood | Electrical arc zip (`f=768`), warm town power-up chord (`f=818`) |

---

## Real CC0 Asset Roster (`src/cc0_assets.py` + `studio-cc0-volume`)

| Category | Poly Haven Asset IDs (`2k`) | Usage in Scene |
| :--- | :--- | :--- |
| **32-Bit `.exr` HDRI** | `autumn_field_puresky` | Sunny suburban sky reflections & natural daylight IBL |
| **2K Box-Projected PBR** | `leafy_grass`, `brown_mud_03`, `concrete_floor_worn_001`, `concrete_layers_02`, `metal_plate`, `roof_09`, `wood_table_worn` | Striped lawn, geological dirt cutaway, containment dome, cooling tower, RPV steel, suburban roofs, yard fence |
| **CC0 3D `.gltf` Models** | `garden_gnome`, `tree_small_02`, `Barrel_01` | Iconic Beat 3B pellet-vs-coal scale prop, backyard trees, diesel generator drum |

---

## Audio Build & Modal Cloud Render Commands

```bash
# 1. Build Edge-TTS narration + 3-layer Foley SFX + dynamic BGM + synced ASS subtitles
python3 episodes/backyard-nuclear-plant/audio/generate_audio.py --rebuild-all
rm -f episodes/backyard-nuclear-plant/audio/output/voice_stem.wav \
      episodes/backyard-nuclear-plant/audio/output/bgm_stem.wav \
      episodes/backyard-nuclear-plant/audio/output/sfx_stem.wav

# 2. HD Visual QA frames (724x1286, 16 spp) -> PNGs + qa_telemetry.json
modal run episodes/backyard-nuclear-plant/render_on_modal.py \
  --qa-frames "1,78,150,278,465,592,665,860" --out qa_frames_nuclear

# 3. Full 0.5s Storyboard QA Strip (range(1, 901, 30) + 900 -> HD contact sheet + telemetry)
modal run episodes/backyard-nuclear-plant/render_on_modal.py \
  --qa-strip --out qa_strip_nuclear

# 4. Budget Draft Preview MP4 (724x1286 @ 30fps, 8 spp, 450 frames + audio & subs)
modal run episodes/backyard-nuclear-plant/render_on_modal.py --draft-preview

# 5. Direct Full HD 1080x1920 @ 60fps (scale=100%, 16-bit PNG -> CRF 15 MP4)
modal run episodes/backyard-nuclear-plant/render_on_modal.py \
  --workers 10 --samples 16 --scale 100 --no-upscale-4k \
  --out backyard_nuclear_plant_1080p.mp4

# 6. Direct Native 4K 2160x3840 @ 60fps (forced scale=200%, 16-bit PNG -> High@L5.2 CRF 15 MP4)
modal run episodes/backyard-nuclear-plant/render_on_modal.py \
  --workers 10 --samples 16 --upscale-4k \
  --out backyard_nuclear_plant_4k.mp4

# 7. Trigger GitHub Actions Cloud Render & Mobile Release (Full HD or Native 4K)
gh workflow run render-episode-4k.yml -f episode=backyard-nuclear-plant -f workers=10 -f samples=16 -f upscale_4k=false
gh workflow run render-episode-4k.yml -f episode=backyard-nuclear-plant -f workers=10 -f samples=16 -f upscale_4k=true
```
