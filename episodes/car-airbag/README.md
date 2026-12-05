# Episode #11 — `car-airbag`
**There's a Live Explosive Inside Your Steering Wheel**

- **Specs:** `9:16` Vertical | **Native 4K `2160×3840 @ 60 fps`** (`1800` frames, `30.000s`, `H.264 High@L5.2`, `CRF 15`) | **Audio:** `AAC 320 kbps @ 48 kHz` Stereo (`-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`)
- **Engine:** Blender 5.3.0 Cycles OPTIX + 16-bit AgX + Real V17 Blendkit/PolyHaven/MPFB2 Assets + Google Colab 1-Click GPU & Modal 10-GPU Pipelines

## 6-Beat Storyboard (`1800` frames @ `60 fps`)

| Beat | Frames | Time | Visual & Engineering Highlight |
|---|---:|---|---|
| **1A–1C** | `1–300` | `0.0–5.0s` | Steering emblem fiery crack macro → A-pillar `10,000 fps` crash POV + windshield spiderweb crack + **`0.012s` Seatbelt Pretensioner** → bumper crumple & gold MEMS signal dive |
| **2** | `301–570` | `5.0–9.5s` | Stage 2 `EXACT` boolean cutaway into steel inflator canister: `0.015s` `2200K` white-hot electric squib spark ignites stacked propellant pellets |
| **3** | `571–870` | `9.5–14.5s` | Solid-propellant combustion (`3-layer fire`) floods `60 L` of cyan `N2` nitrogen gas through stainless filter mesh into folded nylon collar |
| **4A–4B** | `871–1230` | `14.5–20.5s` | **Cornea Reflection Eye Macro** (`15%` blink while airbag explodes in cornea) → **`333 ms` BGM Mute Climax** → `200 mph` horn cover split + tethered nylon bag + backlit cornstarch dust cloud |
| **5** | `1231–1620` | `20.5–27.0s` | **Rewind Twist:** Sealed no-vent bag concrete hit (crimson G-force shockwave) → micro-rewind → **2 rear vent holes** blast white nitrogen plumes turning brick into soft pillow |
| **6** | `1621–1800` | `27.0–30.0s` | Calm real-time safe exhale inside dusty cabin → seamless `<1e-9` whip-pan match-cut back into Frame 1 intact emblem |

## Google Colab QA & 4K Rendering
Open [`colab/render_studio_episode_4k_colab.ipynb`](../../colab/render_studio_episode_4k_colab.ipynb), set `EPISODE = "car-airbag"`, and run:
- **QA Contact Sheet (`60` frames, `0.5s` step):** `MODE = "qa"`, `QA_FRAMES = "strip"`
- **Hero Frame QA:** `MODE = "qa"`, `QA_FRAMES = "1,145,440,720,920,1010,1300,1510,1700"`
- **Draft Preview (`720p 30fps`):** `MODE = "draft"`
- **Final 4K (`2160×3840 @ 60fps`):** `MODE = "4k"` (or `"4k_up"` for fast 1080p → Lanczos 4K)
