# How a Gun Silencer Actually Works — V8.2 Native 4K (60 fps)

**Goyal S Mo** YouTube Short (`16.00s`, `960` frames @ `60 fps`, **True Native 4K `2160×3840`**, **0 hard cuts** — Bullet-Time One-Take).

## Shipped Master Spec
- **Resolution & FPS**: `2160×3840 @ 60.00 fps` (`scale=200%`, Cycles OptiX `14 spp` + GPU OIDN, `960/960` frames rendered across 10 SageMaker NVIDIA L4/A10G GPUs)
- **Video Master**: `H.264 High@L5.2`, `CRF 15`, `21.36 Mbps`, `40.75 MB`, `yuv420p`, `unsharp=5:5:0.45`, `+faststart`
- **Audio & Subtitles**: `AAC-LC 320 kbps @ 48 kHz` (`-13.98 LUFS`, true peak `-1.84 dBFS`), 3-layer Hollywood 9mm gunshot + steel slide rack + brass casing ting + 7-chamber cooling vortex + 122 BPM modern viral science BGM + vector `@zackdfilms` ASS subtitles (`Goyal S Mo` 100% 3D diegetic branding)
- **Visual Highlights**:
  - Real Blendkit Glock + 9mm Parabellum cartridge + 7-chamber smoked-sapphire glass suppressor
  - Dark tactical charcoal gunmetal frame, fine diamond grip checkering, clean chamber, `-4.2 cm` slide blowback + brass ejection
  - Focused `52 W` fiery ignition, turbulent connected 7-chamber baffle smoke cooling from hot gold to cool mist, organic Cycles volumetric exit puff
  - Real 4K `derelict_airfield_02.exr` + real-PBR **3D Outdoor Tactical Ballistics Range** (`silencer_range_bg.py`) with `f/5.6–6.8` shallow-DoF bokeh

## Modular Architecture (`<= 350` lines/file)
- `src/silencer_contract.py` — Pure-Python SSOT (`BEATS`, `EV`, `VOICE_SEGMENTS`, one-take camera splines)
- `src/mat_surfaces.py`, `src/mat_optics.py`, `src/silencer_materials.py` — PBR gunmetal, cobalt glass, volumetric smoke & plasma
- `src/silencer_env.py`, `src/silencer_range_bg.py` — 4K airfield HDRI + 3D tactical shooting range background
- `src/hero_pistol.py`, `src/hero_suppressor.py`, `src/hero_vfx.py` — Hero firearm, 7-chamber silencer, volumetric VFX
- `src/cinema_camera.py`, `src/verify_framing.py`, `src/build_silencer_scene.py` — Continuous camera, framing QA (`20/20 PASS`), scene builder
- `audio/` (`gen_voice.py`, `gen_sfx.py`, `gen_bgm.py`, `gen_subtitles.py`, `generate_audio.py`) — 5-file modular audio pipeline
