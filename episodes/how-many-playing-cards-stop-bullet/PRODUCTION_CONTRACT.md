# S3-20 — "How Many Decks of Playing Cards Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-playing-cards-stop-bullet`
- **Episode ID:** `S3-20` · **Contract SSOT:** [`src/p20_contract.py`](src/p20_contract.py)
- **Format:** `9:16` (`1080×1920` QA / `2160×3840 @ 60 fps` 4K60), `24.00s` (`1440` frames), `AgX - Punchy`
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

---

## 1. Verified Ballistic Science & Creative DNA
1. **Verified Science (Range Tests):** Standard poker-size plastic-coated playing cards (`63.5 × 88.9 mm`, 52 cards ≈ `15.5 mm` thick, ~`0.295 mm`/card) offer minimal resistance singly — a **9×19mm 115gr FMJ** punches straight through 1, 2, and even 5 loose/spaced decks (`~260` cards). When **7–8 dense plastic-coated decks (`364–416` cards, ~`120 mm` clamped tight)** are compressed with zero air gaps, slick polymer-coated cardstock resists tearing, progressively **mushrooms/pancakes the lead slug wider**, and increases cross-sectional friction across hundreds of layers until the bullet comes to a dead stop inside **Deck #8** (`~400` cards).
2. **Single-Scene Continuous World (`Mode D` Nocturnal Poker Lounge):** Warm atmospheric walnut-and-emerald-baize poker room lit by `warm_bar_4k.exr` IBL + overhead `2700K` green-glass brass banker pendant lamp vs cool `6500K` rim backlight + constant hero key/rim on the Glock (zero post-flash blackout!). All 11 beats stay continuously inside the same poker table world (live fire → pocket shred → 5-deck test → rewind → 8-deck C-clamp → Bullet-Cam → in-place optical X-ray → Deck #8 dead-stop → deadpan `2–7` offsuit reveal & fold).
3. **Hero Money-Shot:** Centered optical circular X-ray cutaway (`+X` side, filled with real individual polymer-coated card sheets — zero black voids) showing slick cards flexing and **pancaking** the spinning 9mm slug wider (`1.0× → 1.85×` radius) until friction kills it inside a crumpled **`2♠ / 7♦` offsuit** pocket hand (exact `300.0 ms` digital BGM silence `0.00000` at `f1086..1104`, dead stop at `f1098`).
4. **In-World Branding:** Embossed satin-gold **`GOYAL S MO`** on the locked ZEV/TTI Glock slide (`assets/goyal_zev_glock_master.blend`), 100% in-world 3D, unclipped inside `|NDC X| <= 0.82`.

---

## 2. Locked Script (`74 words` | `24.00s @ 60fps` | `en-US-BrianNeural`)
> *"One poker deck in your pocket won't stop a bullet. Despite Wild West myths, a 9mm shreds one, two, even five decks. So rewind, and stack seven to eight dense, plastic-coated decks tight. That's about four hundred cards clamped rock solid. Every slick card resists tearing and flattens the lead slug wide. That wider metal drags across more layers until friction kills it. You'll survive, though you're still stuck with a terrible pocket hand."*

- **Speech-Free Windows:** `0.00..0.46s` (0ms 9mm gunshot hook), `12.26..12.94s` (Shot 2 + Bullet-Cam), `18.10..18.40s` (exact `300 ms` climax silence), `22.65..24.00s` (`>= 1.35s` silent deadpan fold hold).
- **Subtitles (`subtitles/subtitles.ass`):** `1080×1920`, `Y = 1510 px` (`margin_v = 410`), `DejaVuSans-Bold.ttf`, `62 px`, `#FFFFFF` + `3.5 px` `#000000` outline, `1–4` word Natural Sentence Case, ends `<= 22.70s`.

---

## 3. Studio Asset Bank & Real CC0 Sources (`src/asset_bank.py` & `src/cc0_assets.py`)
- **Permanent Hero Gun:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` Custom ZEV/TTI Glock 9mm via `load_goyal_glock()`).
- **Permanent Hero Actor:** `assets/goyal_hero_master.blend` (75k verts, 197 bones, 20 FACS, groomed hair; pure jet-black pupil bypass + 10:30 eyes-only catchlight).
- **Real CC0 Poker Lounge Props (Blendkit Free API via `load_blendkit_model`):**
  - Poker Table: `6e6f9db6-e0bd-4ebe-9e90-1b49c3abce2f` (*Poker Table*)
  - Ceramic Poker Chips: `34a1e3f4-9600-4bc2-810e-280d73efcc69` (*Nile Club Poker Chips, Ceramic*) & `46b29487-0b83-410b-b8e9-8f55be27a708` (*MONTE CARLO POKER CLUB casino chips*)
  - Whiskey Glass: `a6541fc8-feae-4a8d-bd26-7c57eef3c834` (*Ballantine's whiskey glass*)
- **Real 4K HDRI & 2K/4K PBR Maps (Poly Haven & AmbientCG via `cc0_assets.py`):**
  - **HDRI:** Poly Haven `warm_bar` (`4k .exr`, fallback `brown_photostudio_02` / `studio_small_09`)
  - **Walnut Wood (Table Rail, Ballistic Rack, Room Paneling):** Poly Haven `wood_table_worn`, `wood_cabinet_worn_long`, AmbientCG `Wood099`
  - **Emerald Baize Felt & Linen Cardstock Micro-Weave:** Poly Haven `fabric_pattern_07`, AmbientCG `Fabric087` / `Fabric086`
  - **Padded Leather Table Armrest:** Poly Haven `brown_leather` / `leather_red_02`
- **Precision Hero Playing Cards & Steel C-Clamp:** Rounded-corner beveled poker cards (`63.5 × 88.9 × 0.295 mm`, `R = 3.175 mm`) with PIL-generated 2K front/back textures (`2♠`, `7♦`, casino lattice back, linen air-cushion bump, clearcoat `0.55` for plastic-coated sheen) seated in a grounded machined-steel twin-bolt C-clamp press (`Z_TABLE = 0.780 m → Z_LINE = 1.150 m`).

---

## 4. 11-Beat 9:16 Shot List & Sync Locks (`FPS = 60`, `TOTAL_FRAMES = 1440`)
| Beat | Frames | Time (s) | Action & Camera Craft | Key `EV` Sync |
|---|---:|---:|---|---|
| `1A_GLOCK_MACRO` | `1..74` | `0.00..1.23` | Macro `68mm` Glock live fire, `GOYAL S MO` embossed slide recoil, brass eject | `shot1_fire=2`, `brass_casing_1=16` |
| `1B_POCKET_DECK_SHRED` | `75..166` | `1.25..2.77` | Front-3/4 hero pocket deck shredded, card confetti burst, hero flinch | `deck1_hit=132` |
| `1C_FIVE_DECKS_SHRED` | `167..392` | `2.78..6.53` | Front-3/4 walnut rack: 9mm rips through Decks #1..#5 in sequence | `five_deck_1=258` .. `five_deck_5=370` |
| `2_REWIND_TRACK` | `393..468` | `6.55..7.80` | Coaxial front-3/4 time rewind back into Glock chamber + re-cock | `rewind_start=396`, `rewind_end=462` |
| `3_EIGHT_DECK_CLAMP` | `469..734` | `7.82..12.23` | Elevated 3/4: 8 dense plastic-coated decks slam in & steel C-clamp locks | `stack_start=476`, `stack_lock=612`, `clamp_lock=684` |
| `4A_SHOT2_BULLET_CAM` | `735..784` | `12.25..13.07` | Speech-free Shot 2 + 3/4 locked Bullet-Cam w/ Mach cone (clears Deck #1) | `shot2_fire=740`, `bullet_cam_2=756` |
| `4B_XRAY_PANCAKE` | `785..966` | `13.08..16.10` | Centered `+X` optical X-ray: slick cards flex & pancake lead slug wide | `xray_start=786`, `xray_end=960` |
| `5_FRICTION_DEAD_STOP` | `967..1146` | `16.12..19.10` | Tight 3/4 macro: wide slug drags through Decks #6..#8 → dead stop in #8 | `bgm_silence_start=1086`, `bullet_stop=1098`, `bgm_resume=1104` |
| `6A_HERO_RELIEF` | `1147..1222` | `19.12..20.37` | Front-3/4 hero stunned relief exhale behind intact clamped card brick | `stare_beat=1152` |
| `6B_POCKET_HAND_REVEAL` | `1223..1332` | `20.38..22.20` | Hero holds up crumpled `2♠` & `7♦` offsuit w/ flattened 9mm slug embedded | `card_reveal=1236` |
| `6C_DEADPAN_FOLD` | `1333..1440` | `22.22..24.00` | Deadpan stare, drops `2–7` offsuit face-up on emerald felt, silent hold | `cards_drop=1356` |

---

## 5. Broadcast Audio & QA Gates
- **Master Audio (`audio/output/master_audio.wav`):** `48 kHz` stereo, exact `24.0000s`, **`-14.0 ± 0.15 LUFS`**, **`TP <= -1.5 dBFS`**, **`VO_SNR >= +6.0 dB`**, **0 synth Foley violations** (`audit_sfx_script`), FluidSynth orchestral Western-thriller BGM (`audio/samples/bgm_cards_v1.ogg`) with exact `300 ms` `0.00000` silence (`f1086..1104`).
- **Pre-Render Gates:** `compileall`, `wc -l <= 350` every episode file, `verify_framing_p20.py` `100% PASS`, `<1s` local raycast/contact/pupil/light probe, then Modal EEVEE 30fps animatic → Modal Dual QA (71 Cycles stills + EEVEE motion) → 76-point objective QA (`0 P0, 0 P1`).
