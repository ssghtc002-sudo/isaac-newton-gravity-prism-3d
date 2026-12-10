# #9 How a Tracer Bullet Glows Like a Laser at Night

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO .50 TRACER`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `courtyard_night_4k.exr`
- **SSOT Contract**: `src/tracer_contract.py`
- **Scene Builder**: `src/build_tracer_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/tracer-bullet-glow/src episodes/tracer-bullet-glow/audio
python3 episodes/tracer-bullet-glow/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/tracer-bullet-glow/src
```
