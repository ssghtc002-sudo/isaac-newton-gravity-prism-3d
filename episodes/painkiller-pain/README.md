# Episode #7: How a Painkiller "Knows" Where Your Pain Is

V14 Master Cinema 3D Pharmacology Short (`2160×3840` True 4K, `60 fps`, `1800 frames`, `30.0 s`, `AAC 320 kbps @ 48 kHz`, `-14.0 LUFS`).

## Verified Pharmacology & Visual Concept
Painkillers like ibuprofen have **zero GPS or targeting system**. After dissolution in the gut, molecules flood the entire systemic bloodstream blindly—even reaching your toes—and only take effect where damaged tissue has upregulated **COX-2 enzymes** pumping out pain-amplifying prostaglandins. Ibuprofen physically fits into COX-2's catalytic active site like a molecular key slamming into a lock, quenching prostaglandin production and silencing hyper-sensitized nociceptor pain signals.

## 6-Beat Production Breakdown
| Beat | Frames | Time | Visual Stage & Direction | 3D Plaque |
| :--- | :--- | :--- | :--- | :--- |
| **Beat 1: Hook** | `1–276` | `0.00–4.60s` | Warm evening living room (`3900K` amber key / `8200K` twilight-teal rim): `78mm f/1.9` macro crimson-ivory pill pinch → 3/4 photoreal character swallow → translucent cyan X-ray throat dive. | *Plaque-free* |
| **Beat 2: Twist** | `277–588` | `4.62–9.80s` | Organic crimson arterial bloodstream highway (`f/7.6`): capsule rupture releasing 140 golden molecules surging alongside 72 biconcave red blood cells. | `BLOODSTREAM FLOOD` |
| **Beat 3: 12s Re-Hook** | `589–900` | `9.82–15.00s` | Deep indigo-crimson molecular arena (`f/7.6`): 3 glowing ruby COX-2 dimeric complexes spraying prostaglandin sparks into crackling sapphire nociceptor pain arcs. | `COX-2 PAIN ENZYME` |
| **Beat 4: Climax** | `901–1248` | `15.02–20.80s` | `0.08x` slow-motion macro (`f/1.9`): golden molecular key aligns and **slams shut at `f=1068`** inside a `320 ms` BGM silence drop + 4 toroidal lock rings + damped shake. | *Plaque-free* |
| **Beat 5: Relief** | `1249–1536` | `20.82–25.60s` | Orbital crane (`f/7.6`) up the calming sapphire nerve axon as white-hot pain lightning extinguishes into tranquil blue light. | `SIGNAL BLOCKED` |
| **Beat 6: Payoff & Loop** | `1537–1800` | `25.62–30.00s` | Warm evening living room (`f/7.6`): whole-body golden X-ray fades back into a crisp relieved hero portrait looping smoothly into Beat 1. | `20–30 MIN RELIEF` |

## Technical Specifications
- **Video**: Native `1080×1920` Blender `5.3.0` Cycles OPTIX + GPU OIDN (`use_motion_blur=True, shutter=0.42`, `AgX - Punchy`) → True 4K `2160×3840` Lanczos + ARRI-Alexa bloom (`libx264`, `High@L5.2`, `CRF 15`, `60 fps`, `1800` frames).
- **Audio**: `en-US-BrianNeural` (`-1Hz`) broadcast vocal chain + stereo 3-layer Hollywood Foley SFX + bespoke 3-act D-minor→D-major9 score (`320 ms` climax silence drop `17.53–17.85s`) mastered to `-14.0 LUFS`, True Peak `<= -1.5 dBFS`, `AAC 320 kbps @ 48 kHz`.
- **Render**: `.github/workflows/render-episode-4k.yml` (`episode=painkiller-pain`, `workers=10`, `samples=16`, `upscale_4k=true`) or `--draft-preview` (`724×1286 @ 30fps`, `8 spp`, `900` frames).
