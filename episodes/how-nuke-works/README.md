# Episode: How a Nuclear Bomb Works (`how-nuke-works`)

Single-scene continuous **V18 `@zackdfilms` Direct-Explanation 3D Science Short** (`2160×3840` Native 4K, 9:16 vertical, `60 fps`, `2100` frames / `35.0s`, Blender `5.3.0` Cycles OPTIX + GPU OIDN + 16-bit AgX Compositor).

## Visual Direction
- **Mid-Air Vertical Drop (9:16 Native):** Custom precision-machined vertical thermonuclear bomb falling nose-down over an arid sunlit desert proving ground (`kloppenheim_06_puresky` 32-bit `.exr` HDRI + Poly Haven 2K PBR).
- **Continuous 6-Beat Journey:**
  1. `1..360` (`0–6s`): Free-fall drop → nose radar altimeter flash → time-freeze `132°` cutaway peel → all 20 explosive lenses ignite simultaneously.
  2. `361..720` (`6–12s`): Inward cyan spherical shockwave crushes tamper & hollow champagne-silver plutonium core to half radius (`2×` density) → initiator pulse.
  3. `721..1140` (`12–19s`): Local-space Fresnel X-ray dive straight into the compressed plutonium core → 4-generation 3D atomic fission neutron cascade.
  4. `1141..1440` (`19–24s`): Vertical pullback revealing Stage 1 (blazing below) + mirror-polished gold radiation channel + Stage 2 fusion capsule (above).
  5. `1441..1860` (`24–31s`): Speed-of-light electric-violet X-ray waves outrun slower orange blast debris, crush Stage 2 radially, and fuse sapphire hydrogen nuclei into a blue-white miniature star.
  6. `1861..2100` (`31–35s`): Pullback outside casing → white-gold plasma seam glow → mid-air fireball + expanding white Wilson condensation shockwave ring → clean seamless loop to `f=1`.

## Local Pre-Flight & Cloud Render
```bash
python3 episodes/how-nuke-works/audio/generate_audio.py --rebuild-all
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/how-nuke-works/src
python3 episodes/how-nuke-works/src/verify_framing.py
modal run episodes/how-nuke-works/render_on_modal.py --qa-frames "1,128,255,490,850,1290,1520,1745,1945,2010" --out qa_nuke
modal run episodes/how-nuke-works/render_on_modal.py --workers 10 --samples 12 --scale 200 --out how_nuke_works_4k.mp4
```
