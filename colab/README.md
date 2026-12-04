# Google Colab 1-Click Renderer

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ssghtc002-sudo/isaac-newton-gravity-prism-3d/blob/main/colab/render_studio_episode_4k_colab.ipynb)

`render_studio_episode_4k_colab.ipynb` renders any `episodes/<ep>` short with Blender 5.3 Cycles on a single Colab GPU
(default: `tattoo-macrophage-war`, Native 4K `2160×3840 @ 60 fps`, 12 spp).

1. **Runtime → Change runtime type → GPU** (G4 `RTX PRO 6000` best; L4 / A100 / T4 also work).
2. **Runtime → Run all**.
3. MP4 → `MyDrive/Studio4K_Renders/` + browser download (+ optional GitHub Release via a `GITHUB_TOKEN` Colab Secret).

| Piece | File |
|---|---|
| Orchestrator (GPU detect, multi-worker, resume, QA) | [`src/colab_render_runner.py`](../src/colab_render_runner.py) |
| Chunk encode, studio mux, ffprobe, GitHub Release | [`src/colab_encode_publish.py`](../src/colab_encode_publish.py) |

- **Backend**: RT-core GPUs → `OPTIX` + GPU OIDN; A100/H100/V100 → `CUDA` first (`STUDIO_FORCE_BACKEND=CUDA`).
- **Workers**: 3 concurrent Blender processes on ≥80 GB VRAM, 2 on ≥22 GB, 1 otherwise (capped by RAM/CPU).
- **Resume**: every 150 finished frames → near-lossless `chunk_XXX.mp4` in `MyDrive/Studio4K_Renders/_checkpoints/`;
  re-running skips finished chunks. Delete that run folder to force a fresh render.
- **Local / any GPU box**: `python3 src/colab_render_runner.py --episode tattoo-macrophage-war --mode 4k --blender /path/to/blender`.
