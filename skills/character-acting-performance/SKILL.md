---
name: character-acting-performance
description: Hollywood & Pixar-grade 3D human acting, FACS micro-expressions, eye-led overlapping cascades, body recoil chains, V7 centered straight-back headshot climax recoil, rigid head-bone-locked impact props & payoff prop preservation, inclusive last-frame visibility safety, forearm lowerarm02 twist sharing (killing broken wrists), 3D SDF zero-penetration prop grips, somatic breathing/blinks, 4 rig-safe character archetypes, and local 3D probes P1-P5 for Blender 5.3 MPFB2/Rigify characters. Invoke before animating any character beat, hand-prop grip, or facial reaction.
---

# Character Acting & Performance Mastery Skill (V7 Standard)

Turns stiff "3D puppet" poses into natural, charismatic, live-action human acting across every 9:16 short (`Blender 5.3 MPFB2 / Rigify`, `assets/goyal_hero_master.blend`, 197 bones, 20+ FACS shape keys, `src/studio_rig_ik.py`, `src/studio_v7_headhole.py`, `src/studio_animation.py`).

---

## 1. Mandatory Headless Rig Prep (Zero T-Pose / Zero Pinched Shoulders)

Before keying ANY character frame in headless `--background` Blender 5.3:
1. `eb.use_connect = False` in `EDIT` mode on IK/offset bones.
2. Call `force_rigify_fk_arms()` (kills headless Rigify T/A-pose freeze).
3. Set `arm_mod.use_deform_preserve_volume = True` (dual-quaternion volume preservation prevents candy-wrapper elbow/wrist collapse).
4. Keep `UnderClothes_Shrink(-0.0135)` BEFORE `ARMATURE` on `Hero_Driver_Body`; place garment `Solidify(offset=+0.85)` AFTER `ARMATURE` + `CorrectiveSmooth(ORCO)`.
5. Remember MPFB2 spawns facing **`-Y`** (`yaw = 0° -> -Y`); `+eye_p` looks DOWN, `-eye_p` looks UP.

---

## 2. Killing Broken Wrists & Air-Grabs (Forearm Pronation + 3D SDF Finger Wrap)

### Exact Biomechanical Arm & Wrist Solver (`src/studio_rig_ik.py`)
- **2-Bone IK Hyperextension Clamp**: Strictly clamp target distance **`d <= 0.995 * (L1 + L2)`** and elbow bend angle **`8° .. 145°`** (zero popping straight-arm snaps).
- **Clavicle Coupling**: Drive `clavicle.{L/R}` automatically at **`18–24%`** of upper-arm elevation/reach (hard cap `<= 9.5°`).
- **Forearm Twist Sharing (`_orient_wrist_frame`)**:
  - Real human wrists CANNOT twist axially — the radius rotates around the ulna in the forearm!
  - Decompose target wrist orientation via **`YXZ` swing-twist**; bleed **`55–65%`** of local-Y pronation/supination into **`lowerarm02.{L/R}`** (plus **`15–20%`** into `lowerarm01.{L/R}` whenever twist exceeds `90°`).
  - **Hard Wrist ROM Caps**: Flexion/Extension **`|FE| <= 45°`**, Radial deviation **`<= 20°`**, Ulnar deviation **`<= 30°`**, residual wrist axial Y **`<= 20°`**.
- **Zero-Penetration Prop Grips (Cans, Guns, Phones, Gold Bars, Cards, Ladders)**:
  - Lock wrist strictly in **prop-local rigid frame**: `w_world = prop_center + R_prop @ w_local` so the hand never drifts or slides off moving props.
  - Run a **2-iteration palm lock** (`< 1.5mm` tolerance) + **11-step 3D bisection finger wrap** against the prop's exact cylinder/OBB signed distance field (SDF) offset by `+2.2–4.0mm` skin pad thickness.
  - Never allow fingertips to clip through cans/phones or float >5mm in air; when sipping (`S3-18`), verify lower-lip contact with zero finger obstruction across the mouth!

---

## 3. Eye-Led Overlapping Action & Recoil Cascades (Zero Synchronized Robot Keys)

NEVER key eyes, head, clavicle, spine, and arms on the exact same frame! Break every beat into physical kinetic cascades (at `60 fps`):

| Action Type | Exact Frame Offset Cascade (`60 fps`) |
|---|---|
| **Gaze Shift / Reaction Turn** | Eyes saccade **`+0f`** → Head/Neck **`+4..6f`** (VOR eye counter-rotation `+8..12f`) → Clavicle **`+6..8f`** → Spine **`+8..10f`** → Arms/Hands **`+10..14f`** |
| **Gunshot / Shock Recoil** | Pelvis **`+0f`** → Spine **`+2..3f`** → Upper Arm **`+3..4f`** → Head **`+5..6f`** → Wrist **`+7..9f`** → Fingers **`+8..11f`** |
| **L/R Anti-Twinning Rule** | Always stagger Left vs Right hands, shoulders, and brows by **`±3..6f`** and `±6–12%` amplitude so gestures feel human, never mirrored! |
| **Anticipation & Overshoot** | Lead big grabs/slams/hops with a `4–7f` micro-anticipation dip in the opposite direction, then settle via `damped_spring_step` overshoot (`5–10%`). |

---

## 4. FACS Facial Micro-Acting & Anti-Statue Law

- **Zero `> 2.0s` Statue Freeze**: Every hero beat MUST show continuous living micro-acting — distinct emotional arc across beats (`curious smirk -> tense squint -> recoil shock -> eyebrow double-take -> deadpan payoff`).
- **Avoid 90° Side Profiles** during eye-reaction beats — keep camera `15–45°` off-axis so BOTH eyes, catchlights, and eyebrow asymmetry read clearly!
- **FACS Traps to Avoid**:
  - **Lower-Lid Iris Trap**: On grins/smirks, keep **`CheekSquint = 0.0, EyeWide = 0.22`** so raised lower eyelids never cover the iris.
  - **Jaw Clamp**: Never open `jaw > 14°` (`<= 6.5°` on `shock_gasp` prevents cartoonish O-mouth).
  - **Natural Blinks**: Asymmetric **`3f` close (`50ms`) / `5f` open (`83ms`)** synced to head turns or shock peaks (`1` blink every `2.5–4.0s`).
  - **Eye Convergence**: Use `solve_world_gaze_angles()` with **`0.7°` binocular convergence** on close props/lens — zero wall-eyed drift!
- **Continuous Somatic Micro-Life**:
  - **Asymmetric Breathing (`0.24–0.32 Hz`)**: Drive chest/clavicle lift with `0.55 * sin(ph) - 0.14 * sin(2 * ph)` (sharper inhale, relaxed exhale).
  - **Contrapposto Weight Shift**: Subtle `±4–8mm` pelvis sway & `±1.2°` shoulder counter-tilt across standing holds.

---

## 5. V7 Headshot Climax, Bone-Locked Props & Last-Frame Safety

1. **V7 Headshot Climax Centered Straight-Back Recoil Law**:
   - On tight headshot close-ups, animate crisp **centered straight-back recoil** (pure axial backward head/neck snap + damped settle keeping the forehead centered in the 9:16 gate).
   - **NEVER apply legacy sideways slumps (`+29°` lateral lean + `14cm` drop)** — sideways slumps shove the hero's head & 3D forehead bullet hole off the right edge of the 9:16 frame!
2. **Rigid Bone-Locked Impact Props & Payoff Prop Preservation (`src/studio_v7_headhole.py`)**:
   - Parent impact geometry (`V7_HeadHole_Axis` / `V7_HeadHole_Tube`) directly to the **`head` bone** (`parent_type = "BONE", parent_bone = "head"`, **`<= 0.001 mm` rigid slip** across every recoil frame).
   - Preserve hero payoff props (`S3-18` Can #12, `S3-21` glowing Snake-II Nokia, etc.) cleanly inside safe 9:16 NDC bounds (`|NDC X| <= 0.82`, `NDC Y >= -0.50`, clear of subtitles) throughout the impact beat (pair with `keep_prop_below_m` framing offset when needed).
3. **Inclusive Last-Frame Visibility Safety (`src/studio_animation.py`)**:
   - **NEVER** place a prop show/drop visibility key exactly at `f = TOTAL_FRAMES` (triggers a 1-frame final-frame pop/disappearance in 100%-frame 5s QA!).
   - Always place exit/drop keys at **`TOTAL_FRAMES + 5`** (past render end) or bound `keyframe_visibility(obj, windows, total_frames=tf)` cleanly with inclusive end-frame windows so `f = TOTAL_FRAMES` holds cleanly with zero pop.

---

## 6. Four Rig-Safe Character Archetypes (Instant Series Variety, Zero Rig Breakage)

Never modify the 197-bone MPFB rig, `Hero_Driver_Body` topology, `UVMap`, or 21 FACS shape keys. Vary casting across episodes strictly via non-destructive GN hair modifiers, facial-curve visibility/scale, wardrobe silhouette toppers (`SurfaceDeform`), and shader params:
1. **Clean-Shaven Espresso (Default Hero)**: Full groomed hair (`Mel 0.70–0.78`), BabyHair ON, Stubble OFF, crisp tailored casual shirt.
2. **Rugged Chestnut 3-Day (Workshop / Range / Loft / Bowling)**: Hair GN wave (`Scale=22, Amp=2.5mm*Intercept`), `Mel 0.50–0.62, Red 0.32`, 3-day stubble curves (`1.4mm`) + skin Voronoi follicle shadow (`fac=0.28`), rolled-forearm flannel/ripstop + undershirt collar peek.
3. **Veteran Salt-&-Pepper Crop (Heavy Tactical / Vault)**: Hair GN `TrimCurve(End=0.26..0.38)` + 22% silver strands (`Random>0.78 -> Mel 0.04`), heavy `2.0mm` stubble (`20%` silver) + skin `fac=0.36`, structured vest/jacket.
4. **Sun-Bleached Tousled Blonde (Patio / Summer / Casual)**: Hair GN tousled wave (`Scale=16, Amp=4.2mm*Intercept`), `Mel 0.26–0.38` (sunlit tips `-0.08`), light stubble (`0.65×`), loose sunlit summer cotton shirt.

---

## 7. Mandatory `< 1s` Local 3D Acting & Anatomy Probes (P1–P5)

Run headless Blender `--background` verification BEFORE any cloud GPU render:
- **P1 (Wrist & Forearm ROM)**: `|FE| <= 45°`, `lowerarm02` axial twist share `0.50–0.70`.
- **P2 (IK, Quaternion & Bone-Lock Continuity)**: Reach `<= 0.995*(L1+L2)`, `0` single-frame bone quaternion flips `> 90°`, head-bone impact props `<= 0.001 mm` slip, and `0` prop visibility pops on `f = TOTAL_FRAMES`.
- **P3 (Hand-vs-Prop & Cloth BVH)**: Evaluated depsgraph `BVHTree` signed clearance `>= -0.8mm` on held props, `>= 3` fingertips within `5mm` of grasp surface, garment-over-skin `>= 0.8mm`, payoff props inside safe NDC.
- **P4 (Floor Grounding)**: Boot soles within `±3mm` of floor/rung surface (`0` floating feet or sunk ankles).
- **P5 (Anti-Freeze)**: Head/face/hand angular velocity `RMS >= 0.15°` across every 2.0s hero window.
