# #6 How a Hollow-Point Bullet Mushrooms Inside a Target

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO LAB-06`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `studio_small_09_4k.exr`
- **SSOT Contract**: `src/hollowpoint_contract.py`
- **Scene Builder**: `src/build_hollowpoint_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/hollow-point-mushroom/src episodes/hollow-point-mushroom/audio
python3 episodes/hollow-point-mushroom/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/hollow-point-mushroom/src
```
