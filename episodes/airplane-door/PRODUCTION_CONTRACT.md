# PRODUCTION CONTRACT — Episode #17: `airplane-door` (V14 Master Cinema)

**Title:** What Happens If You Pull an Airplane Exit Door Mid-Flight?  
**Format:** True 4K (`2160×3840`) / Draft 720p (`724×1286`), 9:16 Vertical, `60 fps` (`1800` frames, `30.0s`).

## Creative DNA (Zero-Clone Unique Identity)
- **Color & Lighting Signature:** High-Altitude Storm-Sapphire (`7800–9500K` cabin mood + cobalt lightning) vs. Emergency Crimson/Amber (`2600–3800K` glowing `EXIT` sign & floor path) transitioning at `700 ft` to warm Golden-Hour Runway Sunset blasting through the open door!
- **Hero Signature Money-Shot:** Seamless Cabin-to-Fresnel-X-Ray cutaway exposing the oversized **Wedge Plug Door** seated against **12 titanium frame stops**, pinned outward by **8.2 PSI (`20,000 lbs`) = 5 translucent holographic wireframe SUVs**, followed by the real-world **Asiana 8124 (700 ft) loophole** where the 5 SUVs dissolve and ONE pull snaps the handle `180°`, pulls the plug door inward, and blasts it outward into a **170-mph swirling hurricane windstorm**!

## Single Source of Truth (`src/airplane_contract.py`)
- Cabin Floor: `Z = 0.0`, Fuselage axis: `Y`, Port exit door: `X = -1.68, Y = 0.0, Z = 0.96`.
- Handle Grip World: `C.handle_grip_world_at(frame)` (exact 0.000mm IK target for passenger's hands).
- Door Kinematics: `C.handle_rot_deg_at(f)`, `C.door_inward_m_at(f)`, `C.door_swing_deg_at(f)`.
- 5-SUV Formation: `C.SUV_FORMATIONS` & `C.suv_visibility_at(f, idx)`.
- Plaque Discipline: Beats 1, 4, 5B, 6 are **100% plaque-free**. Exactly 3 chamfered obsidian plaques on `f/7.5+` explanatory windows (`LABELS` in `airplane_contract.py`).

## Dedicated Single-Responsibility Crew (`1 Agent = 1 Task`)
1. `airplane_materials.py` — V14 3-layer PBR, Shadow-Ray glass, Fresnel X-ray, holographic SUV shader
2. `cabin_env.py` — Commercial jet narrow-body cabin, seats, bins, EXIT sign, storm clouds + lightning + 700 ft sunset approach
3. `plug_door_asset.py` — Multi-part Type-I wedge plug door, 12 stops, crimson handle, articulated hinge, 8.2 PSI arrows, 5 wireframe SUVs, 170-mph hurricane ribbons & flying safety cards
4. `passenger_character.py` — 4K MPFB2 traveler, 2K alpha-feathered hair, living eyes/saccades, 2-hand handle yank IK + wind stagger
5. `cinema_camera.py` + `verify_framing.py` — 6-beat dynamic 1.8–3.0s pattern-interrupt camera, shallow macro DOF, damped shake, framing auditor
6. `labels_3d.py` — 3 AgX-safe dark obsidian 3D plaques
7. `audio/gen_voice.py` — `edge-tts` (`en-US-BrianNeural`) with micro-pauses & vocal polish
8. `audio/gen_subtitles.py` — V14 boxless lower-third karaoke `.ass` / `.srt`
9. `audio/gen_sfx.py` — 3-layer Hollywood Foley (handle clank, thunder, cabin hum, 5-SUV lock, pressure hiss, climax latch snap + door pop + 170 mph wind)
10. `audio/gen_bgm.py` — 3-act dynamic aviation tension score + `350 ms` climax silence drop (`21.25–21.62s`)
11. `audio/generate_audio.py`, `build_airplane_scene.py`, `render_on_modal.py` — Master audio mix (`-14.0 LUFS`), scene integrator & Modal 10-GPU cloud pipeline.
