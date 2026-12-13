# PRODUCTION CONTRACT — `how-tank-fires-shell` (#05, V19 Native 4K)

- **Episode Slug:** `how-tank-fires-shell`
- **Title:** How a Tank Fires a Massive Shell
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2040` frames (`34.00 s`)
- **Audio Version:** `v1_tank_fires_shell_34s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/tank_contract.py`](src/tank_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode D → Mode C Hybrid — Warm Tungsten Turret Interior (`2600–3100 K` armored interior cage lamps + deep olive-steel shadows) bursting into Bright Desert Proving-Ground Daylight (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.8°` desert sun key)** when tracking the Mach-5 dart exiting the 120 mm smoothbore muzzle, then whipping back into the warm tungsten turret cradle for the 50-ton hydraulic recoil, nitrogen return, and smoking stub ejection.
2. **Hero Signature Money-Shot:** True-scale **M256 / Rh-120 L/44 120 mm Smoothbore Cannon** (`5.28 m` tube along `+X`, forged steel vertical-wedge breechblock, CNC-machined solid wall-thickness chamber cutaway on `-Y`, twin hydro-pneumatic recoil & nitrogen recuperator cylinders) delivering a **3-Stage Mechanical Climax**:
   - **80,000 PSI Combustible-Case Vaporization & Mach-5 APFSDS Sabot Peel** (3 aluminum sabot petals peeling radially away from the glowing tungsten fin-stabilized dart in sunlit desert slow-mo),
   - **50-Ton Hydraulic Recoil (`305 mm` rearward barrel stroke) + Compressed Nitrogen Glide**,
   - **Breech Wedge Drop & Smoking 145 mm Metal Base Stub Clang** onto the armored steel turret floor while the loader readies the next 45-lb round.
3. **Exact Director-Approved Verbatim Script (`96 words`, `34.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.08–7.23 s`):** *"Inside a tank, a loader rams a forty-five-pound shell into the cannon. Instantly, a heavy steel wedge snaps upward, locking the breech shut."*
   - **B2 (`7.65–15.00 s`):** *"The gunner fires, sending an electric jolt straight into the primer. Propellant and the entire combustible casing burn away in milliseconds."*
   - **B3 (`15.32–23.03 s`):** *"Eighty thousand PSI blasts a Mach-five dart out, shedding its outer sleeve. Massive hydraulic cylinders soak up that violent fifty-ton kick."*
   - **B4 (`23.55–33.35 s`):** *"Compressed nitrogen then glides the heavy barrel forward again. The breech drops open, spitting out only the smoking metal base stub. Seconds later, the loader already has the next shell ready."*
4. **Orchestral & Real-Foley Sonic Palette:** Heavy brass, contrabass, low French horns, and rolling timpani/taiko armored warfare score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_tank_fires_shell.ogg`) with **exact `300 ms` true digital BGM silence (`f = 900..918`, peak `0.00000`)** right before the seismic 120 mm blast; layered real CC0/PD Foley (`pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`) for heavy shell ram thud, steel breech CLANK, 28V electric primer snap, 80,000 PSI cannon boom, supersonic sabot wind-peel hiss, pressurized hydraulic groan, nitrogen pneumatic glide, and resonant steel base-stub floor clang.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC wall-thickness chamber cutaway, electric primer spark, AgX amber-gold combustible-case plasma, hydraulic piston travel, and smoking steel stub. Official channel mark **`"GOYAL S MO 120MM"`** physically machined/stenciled on the `-Y` face of the forged-steel breech block at `(-0.180, -0.182, +0.065)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..2040` @ `60 fps`, `34.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_LOAD_BREECH_LOCK` | `1..450` | `0.00–7.50` | Mode D warm tungsten turret macro (`42→52 mm`): loader rams 45-lb 120 mm M829 shell into open breech (`f=12..186`), forged-steel vertical wedge snaps upward (`f=264..312`) locking breech shut and displaying `"GOYAL S MO 120MM"` | `shell_ram_start=18`, `shell_ram_thud=186`, `breech_wedge_start=264`, `breech_clank=312` |
| `B2_ELECTRIC_BURN` | `451..918` | `7.52–15.30` | Cutaway chamber close-up (`55→68 mm`): gunner pulls fire switch (`f=498`), 28V electric jolt arcs into center base primer (`f=558`), propellant & combustible cellulose-nitrocellulose casing vaporize in molten amber-gold AgX flash (`f=684..898`) → **exact `300 ms` BGM silence (`f=900..918`)** | `gunner_fire=498`, `electric_snap=558`, `propellant_ignite=684`, `bgm_silence_start=900`, `bgm_resume=918` |
| `B3_MACH5_SABOT_RECOIL` | `919..1410` | `15.32–23.50` | **Mode D→C Climax (`38→75→48 mm`)**: 80,000 PSI seismic cannon blast (`f=918`), Mach-5 tungsten dart erupts from 5.28 m muzzle into bright desert sky (`f=996`), 3 sabot petals peel outward in slow-mo (`f=1074`), whip back into turret cradle as 50-ton recoil slams barrel `-0.305 m` back into hydraulic cylinders (`f=1188..1332`) | `cannon_fire=918`, `muzzle_exit=996`, `sabot_shed=1074`, `recoil_kick=1188`, `hydraulic_groan=1206` |
| `B4_NITROGEN_STUB_RELOAD` | `1411..2040` | `23.52–34.00` | **Mode D Turret Payoff (`48→40 mm`)**: compressed nitrogen recuperator glides barrel smoothly back to battery (`f=1428..1566`), breech wedge drops open (`f=1614`), dual extractors spit out ONLY the smoking 145 mm steel base stub (`f=1662`) clanging onto turret floor (`f=1758`), loader brings next shell ready (`f=1860`) beside `"GOYAL S MO 120MM"` | `nitrogen_glide=1428`, `battery_return=1566`, `breech_drop=1614`, `stub_eject=1662`, `stub_clang=1758`, `next_shell_ready=1860` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (M256 120 mm L/44)
- **Bore Axis:** `+X` (`Y = 0.0`, `Z = 0.0`); camera views cutaway breech & recoil cradle from `-Y` looking `+Y`.
- **Forged Breech Ring:** `X = -0.34..+0.08 m` (`0.42 m × 0.36 m × 0.40 m`); vertical sliding steel wedge at `X = -0.18 m` (`Z = -0.155 m` open → `0.000 m` locked).
- **120 mm Chamber & Smoothbore Tube:** Chamber `X = +0.08..+0.66 m` (`120 mm` ID, `205 mm` OD machined cutaway on `-Y`); bore evacuator bulge at `X = +2.45 m`; muzzle at `X = +5.28 m` (`L/44`).
- **Hydro-Pneumatic Recoil Cradle:** Twin lower hydraulic brake cylinders + upper compressed-nitrogen recuperator cylinder along `X = +0.14..+1.36 m`, `Z = ±0.165 m`; recoil travel `ΔX = -0.305 m`.
- **Turret Basket Floor:** `Z = -0.72 m`; breech brand stencil `"GOYAL S MO 120MM"` at `(-0.180, -0.182, +0.065)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K desert daylight exterior) + `studio_small_09` warm turret bounce.
- **2K Box-Projected PBR Materials:** `metal_plate` (forged gunmetal breech & machined chamber), `painted_metal_shutter` (olive/tan turret interior armor), `aerial_rocks_04` (desert proving-ground terrain outside muzzle), `rusty_metal_02` (heat-blued base stub & scorched bore).
- **Audio Samples (`audio/samples/`):** `bgm_how_tank_fires_shell.ogg`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`.
- **QA Hero Frames (`8`):** `(90, 320, 565, 810, 1020, 1110, 1265, 1740)`.
