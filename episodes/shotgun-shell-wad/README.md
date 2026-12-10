# #4 How a Shotgun Shell Fires 9 Bullets At Once

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO 12GA`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `autumn_field_4k.exr`
- **SSOT Contract**: `src/shotgun_contract.py`
- **Scene Builder**: `src/build_shotgun_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/shotgun-shell-wad/src episodes/shotgun-shell-wad/audio
python3 episodes/shotgun-shell-wad/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/shotgun-shell-wad/src
```
