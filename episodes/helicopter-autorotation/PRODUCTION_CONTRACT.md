# Episode #5 Production Contract — Helicopter Autorotation (V3 Unified 1:1 Pro)

- **Title**: *Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock*
- **Format**: `9:16` Portrait (`1080×1920` native Cycles OPTIX + GPU OIDN -> `2160×3840` True 4K Lanczos, `60 fps`, `1800 frames`, `30.0 s`)
- **Color**: `AgX - Punchy` | **Audio**: `48 kHz` Stereo, `-14.0 LUFS`, `<= -1.5 dBFS` True Peak, `AAC 320 kbps` (`audioVersion: v3_cinema_foley`)

## Unified 1:1 Airbus H145 Spatial Contract (`Heli_Root`)
- **Axes**: `+X` Right, `-Y` Nose Forward, `+Y` Tail Aft, `+Z` Up (`11.5 m` fuselage, `10.90 m` 4-blade articulated rotor, stepped tubular skids flush at exact local `Z = -1.100 m`).
- **Hollow Cabin & Crew**: Both 4K MPFB2 olive-tactical aviators (`Heli_Pilot` at `(0.42, -1.52, 0.00)`, `Heli_CoPilot` at `(-0.42, -1.52, 0.00)`, `yaw_deg = 0.0` facing `-Y`), seats, glass MFDs, pulsing `ENG OUT` bar, live 3D `ENG`/`ROTOR` needles, collective/cyclic levers, and `0.44 m` eye softbox + red caution bounce lights are parented directly inside `Heli_Root` and stay visible across all 1800 frames.
- **Dorsal X-Ray Clutch**: `1:1` 12-sprag cam freewheeling clutch at `(0.00, -0.35, +1.96)` + seized crimson turbine shaft at `(0.34, 0.58, +1.96)` inside `Heli_Root`, revealed via local-space hollow cyan Fresnel X-ray (`f=248..570`).
- **Rooftop Helipad**: Full-scale `18 m` weathered concrete skyscraper pad at exact `Z = 18.000 m`; touchdown `Heli_Root.z = 19.100 m` -> `19.100 - 1.100 = 18.000 m` (`0.000 mm` skid error).

## Seamless 5-Act Editorial Architecture (Only 4 Hard Cuts: `571, 961, 1291, 1451`)
1. **Act 1 (`1..570`, ZERO hard cuts)**: Exterior flaming starboard turbine (`1..92`) -> seamless fly-through straight through fading center windshield (`92..124`) -> Beat 1B panic cockpit facing both olive-tactical pilots & crashing `ENG 0%` dial (`124..234`) -> rises UP through cabin roof into Beat 2 dorsal X-ray 12-sprag clutch (`234..570`).
2. **Act 2 (`571..960`, cut @ 571)**: Wide golden-hour autorotation glide with 6 silky 64-segment emerald upward ribbon arrows.
3. **Act 3 (`961..1290`, cut @ 961)**: Forced-perspective veined 3D botanical maple samara (foreground-left) matched to full-scale 1:1 H145 (right), each with ONE 64-segment helical lift ribbon.
4. **Act 4 (`1291..1450`, cut @ 1291)**: Label-free `f/3.6` shallow-DOF bokeh close-up inside descending H145 cockpit (`128 -> 31 ft` radar altimeter, Pilot hauling collective UP).
5. **Act 5 (`1451..1800`, cut @ 1451, ZERO cut between Flare & Touchdown)**: Continuous heroic exterior 30-ft `+22°` nose-up flare (`+4.4°` blade coning) -> exact `0.000 mm` flush rooftop touchdown + expanding golden dust wave.
