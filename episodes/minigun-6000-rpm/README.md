# #2 How a Minigun Fires 6,000 Bullets/Min Without Melting

- **Channel**: `Goyal S Mo` (in-world 3D mark: `GOYAL S MO • M134`)
- **Format**: 9:16 3D Science & Ballistics Short (`16.00 s`, `FPS = 60`, `960` frames, Cycles + `AgX - Punchy`)
- **4K HDRI**: Poly Haven `industrial_sunset_02_4k.exr`
- **SSOT Contract**: `src/minigun_contract.py`
- **Scene Builder**: `src/build_minigun_scene.py`
- **V19 Audio**: `audio/generate_audio.py --rebuild-all` (`FluidSynth` real orchestral MIDI score cached in `audio/samples/`, layered Foley, `-14.0 ± 0.15 LUFS`, `0.000000` climax BGM silence, pixel-locked sentence-case ASS subtitles)

## Quick Verify
```bash
python3 -m compileall -q episodes/minigun-6000-rpm/src episodes/minigun-6000-rpm/audio
python3 episodes/minigun-6000-rpm/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/minigun-6000-rpm/src
```
