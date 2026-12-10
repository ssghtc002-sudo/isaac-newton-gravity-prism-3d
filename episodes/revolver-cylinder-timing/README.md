# #5 How a Revolver Fires Without Ever Jamming

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO .357`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `quarry_02_4k.exr`
- **SSOT Contract**: `src/revolver_contract.py`
- **Scene Builder**: `src/build_revolver_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/revolver-cylinder-timing/src episodes/revolver-cylinder-timing/audio
python3 episodes/revolver-cylinder-timing/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/revolver-cylinder-timing/src
```
