# #1 How an AK-47 Fires Even Packed With Mud

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO • 7.62`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `forest_slope_4k.exr`
- **SSOT Contract**: `src/ak47_contract.py`
- **Scene Builder**: `src/build_ak47_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/ak47-mud-piston/src episodes/ak47-mud-piston/audio
python3 episodes/ak47-mud-piston/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/ak47-mud-piston/src
```
