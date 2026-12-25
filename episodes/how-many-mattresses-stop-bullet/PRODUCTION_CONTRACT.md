# S3-16 — "How Many Mattresses Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-mattresses-stop-bullet`
- **Contract SSOT:** [`src/p16_contract.py`](src/p16_contract.py) (`FPS=60`, `TOTAL_FRAMES=1440`, `24.00s`, `1080×1920`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Zero-Clone Creative DNA & Verified Ballistics
1. **Lighting Mode:** Mode D Cozy Nocturnal Bedroom (`studio_small_09` 4K `.exr` HDRI + warm `2600K` walnut bedside lamp vs cool `6500K` moonlit bedroom window + constant nocturnal key/rim on Glock so post-flash frames never black out).
2. **Hero Gun (Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair; crouched behind upright mattresses Beats 1B–6A, climbing wooden ladder onto 3-mattress bed tower Beats 6B–6C).
4. **Verified Science:** Live ballistic tests (Demolition Ranch / Edwin Sarkissian / MythBusters-adjacent 9mm FMJ testing) confirm a single standard innerspring mattress is mostly hollow air pockets plus thin 13–15 gauge steel wire coils — a `9×19mm` 115gr FMJ (`~355 m/s`) punches clean through Mattress #1 without meaningfully slowing down. Stacking **three thick hybrid/innerspring mattresses tightly (zero gaps)** forces steel Bonnell/pocket coils to clip and yaw/tumble the spinning 9mm sideways (`0° → 88°`), presenting `~2.1×` frontal drag so dense viscoelastic foam wraps around the flat side and stops the slug dead inside Mattress #3.
5. **Hero Money-Shot:** Centered optical circular X-ray cutaway (`+X` side, `72`-seg) through the 3-mattress stack showing a high-carbon steel coil clipping & sparking the spinning 9mm into a broadside tumble → dense golden-cream memory foam billowing and wrapping around the flat slug deep inside Mattress #3 → exact `300 ms` `0.00000` digital BGM silence (`f1098..1116`) at dead-stop (`f1110`) → wide bedroom reveal of the 3-mattress horizontal bed tower + leaning wooden ladder payoff.

## 2. Locked Script (`73 words`, `24.00s @ 60fps`, `en-US-BrianNeural`)
1. *"Flipping your mattress up for cover won't save you."*
2. *"Inside, it's mostly empty air and thin wire springs."*
3. *"A 9mm round punches straight through without slowing down."*
4. *"Rewind the shot, and stack three thick mattresses tight."*
5. *"Steel coils clip the spinning bullet, tumbling it sideways."*
6. *"Dense foam wraps around that flat side, choking its speed."*
7. *"Deep inside mattress three…"* *[300ms exact silence]* *"it stops dead."*
8. *"That'll save you, though climbing into bed now takes a ladder."*

## 3. Verified Real CC0 / Studio Asset Bank Sources (ZERO Boxy `bmesh` Toys)
- **Hero Gun:** `assets/goyal_zev_glock_master.blend` (`src/asset_bank.load_goyal_glock`) — embossed `GOYAL S MO` slide, spiral fluted barrel, tritium sights.
- **Hero Character:** `assets/goyal_hero_master.blend` (pre-baked MPFB2 `.blend`, jet-black pupil bypass + off-axis 10:30 catchlight).
- **Quilted Mattresses (Blendkit Free API via `src/cc0_assets.load_blendkit_model`):**
  - `a007a8b9-7d79-420b-953b-d804dcfc41c1` (*Diamond Pattern Mattress - Full Size*)
  - `42a58f8d-fdff-4212-8c9b-98d42b0328bf` (*Cover Mattress - Full Size*)
  - `fc985bec-204c-45ab-8dfc-5f7225991392` (*Mattress Base - Full Size*)
- **Steel Coils / Helical Springs (CC0 / Printables STL + high-res swept coils):**
  - Blendkit CC0 `18fe5728-e7a7-42da-9b30-973d6ca2b7e7` (*Spring (Rigged)*)
  - Printables STL `1103795` (*Dynamic Helical Coil Spring*) for interior cutaway coil arrays (supplemented by `>= 64`-seg helical spring steel sweeps for pocket/Bonnell grids inside the beveled X-ray interior).
- **Wooden Bedroom Ladder (CC0 Poly Haven + Blendkit):**
  - Poly Haven CC0 `wooden_ladder` / `wooden_ladder_02` (`src/cc0_assets.load_polyhaven_model`)
  - Blendkit CC0 fallback `0c84a4ec-b14b-4b1f-acfe-16e5e2043801` (*Wooden Ladder*, 5,055 faces) & `98ebf66f-2d79-41d1-ae65-5141e464563f` (*Ladder*).
- **Bedroom Furniture, HDRI & 2K/4K PBR (CC0 Poly Haven & AmbientCG):**
  - HDRI: Poly Haven `studio_small_09` (`4k .exr`).
  - Furniture: Poly Haven `vintage_day_bed` / `old_bed_frame`, `alarm_clock_01`.
  - PBR Maps (`box_projection=True, box_blend=0.25`): AmbientCG `Fabric087` (quilted mattress ticking), `Foam003` / `AcousticFoam003` / `Styrofoam004` (dense open-cell memory foam interior), Poly Haven `fabric_pattern_07` (duvet), `wood_floor` & `wood_table_001` (bedroom floor & bedframe).

## 4. 12-Beat Single-World 9:16 Choreography (`FPS=60`, `1440f`)
| Beat | Frames | Time (s) | Camera & Visual Action |
|---|---|---|---|
| `1A_GLOCK_MACRO` | `1–78` | `0.00–1.30` | `0ms` Shot 1 (`f2`), amber muzzle plumes, `GOYAL S MO` slide recoil, brass eject (`f16`) |
| `1B_FLIPPED_MATTRESS` | `79–162` | `1.32–2.70` | Front-3/4 cozy bedroom; hero crouching behind single upright mattress (`Z=0..1.18m`), eyes peeking over top |
| `1C_HOLLOW_SPRINGS` | `163–336` | `2.72–5.60` | In-place cutaway revealing empty air pockets + thin wire springs; 9mm enters Mattress #1 (`f336`) |
| `1D_CLEAN_EXIT` | `337–504` | `5.62–8.40` | Front-3/4 exit burst (`f392`) with zero slowdown; slug whips straight past hero chest line (`f442`) |
| `2_REWIND_TRACK` | `505–560` | `8.42–9.33` | Coaxial front-3/4 time-rewind (`f506–558`) pulling 9mm back into Glock barrel |
| `3_THREE_MATTRESS_STACK` | `561–672` | `9.35–11.20` | Elevated front-3/4: 3 thick `0.28m` mattresses slam together tight (`f564–660`, zero gaps) |
| `4A_SHOT2_BULLET_CAM` | `673–742` | `11.22–12.37` | Speech-free Shot 2 (`f680`) → locked 3/4 Bullet-Cam (`d(cam-bullet)/df=0`), cuts cleanly `>=0.25m` before Mattress #1 |
| `4B_XRAY_COIL_TUMBLE` | `743–918` | `12.38–15.30` | Centered macro X-ray (`+X`): steel coil clips spinning 9mm (`f786`), sparks fly, bullet yaws `0°→88°` sideways |
| `5_XRAY_FOAM_STOP` | `919–1176` | `15.32–19.60` | Macro X-ray into Mattress #3: dense foam wraps flat side → `300ms` silence (`f1140–1158`) → dead stop (`f1152`) |
| `6A_SURVIVE_RELIEF` | `1177–1248` | `19.62–20.80` | Front-3/4 hero peeking over untouched rear of Mattress #3, deadpan relief exhale |
| `6B_LADDER_REVEAL` | `1249–1308` | `20.82–21.80` | Wide bedroom reveal: 3 mattresses stacked horizontally on bedframe (`Z_top=1.32m`) + tall wooden ladder |
| `6C_LADDER_CLIMB` | `1309–1440` | `21.82–24.00` | Hero climbs wooden ladder rungs onto lofty top quilt; `>=1.12s` silent deadpan payoff hold (`subs end <= 22.88s`) |

## 5. Broadcast Audio & Subtitle Spec (V22 Verified)
- **VO:** `en-US-BrianNeural`, waveform-anchored, `0.00..0.46s` & `11.16..11.88s` & `19.00..19.30s` & `22.88..24.00s` speech-free.
- **SFX:** `100%` real CC0 WAVs via `studio_sfx_engine` (`0` synth violations in `audit_sfx_script`).
- **BGM:** Multi-track FluidSynth MIDI (`audio/samples/bgm_mattresses_v1.ogg`) with exact `300 ms` (`0.00000`) digital silence at `f1140..1158`.
- **Master Loudness:** `-14.0 ± 0.15 LUFS`, True Peak `<= -1.5 dBFS`, `VO >= +6.0 dB` over SFX, `48 kHz` stereo WAV.
- **Subtitles:** `subtitles/subtitles.ass`, `1–4` word Natural Sentence Case, `DejaVuSans-Bold.ttf`, `62 px`, locked `Y = 1510 px` (`margin_v = 410`), `#FFFFFF` + `3.5 px` `#000000` outline, drop by `<= 22.88s`.
