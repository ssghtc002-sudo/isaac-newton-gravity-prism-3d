"""
ai_3d_gen_modal.py — Cloud GPU Hero 3D `.glb` Generator (`Tencent Hunyuan3D-2` on Modal L4/A10G + `studio-cc0-volume`)

When a bespoke hero subject is not available in Poly Haven / NIH 3D / NASA CC0 catalogs (e.g. Mantis Shrimp,
Swiss Lever Escapement, Titanic Bulkhead Section, Car Airbag Inflator, Woodpecker Skull), generate a real
sculpted high-poly `.glb` mesh in ~25–45 seconds on a Modal 24GB GPU — ZERO local Blender or manual modeling!

Recommended 2-Step Studio Workflow:
  1. Generate a clean isolated white-background reference image (`ref.png`) via Antigravity `generate_image`
     (or pass `--prompt "..."` to synthesize a studio reference image automatically via SDXL-Turbo).
  2. Run on Modal Cloud GPU (caches weights & outputs permanently in `studio-cc0-volume`):
       modal run src/ai_3d_gen_modal.py --name mantis_shrimp --image ref.png --out episodes/mantis-shrimp/assets/mantis_shrimp.glb
  3. Import straight into Blender 5.3.0 scene via `cc0_assets.import_3d_asset(cc0_assets.resolve_ai_model("mantis_shrimp"))`!
"""
from __future__ import annotations

from pathlib import Path
import modal

STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

ai3d_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "build-essential",
        "ca-certificates",
        "curl",
        "git",
        "libgl1",
        "libglib2.0-0",
        "libgomp1",
    )
    .pip_install(
        "torch==2.5.1",
        "torchvision==0.20.1",
        "diffusers>=0.31.0",
        "transformers>=4.46.0",
        "accelerate>=1.1.0",
        "huggingface_hub>=0.26.0",
        "rembg[gpu]>=2.0.59",
        "onnxruntime-gpu>=1.19.0",
        "trimesh>=4.5.0",
        "pygltflib>=1.16.0",
        "pymeshlab",
        "einops",
        "omegaconf",
        "pillow",
        "scipy",
        "scikit-image",
        "opencv-python-headless",
        "pyyaml",
        "tqdm",
        "ninja",
    )
    .run_commands(
        "git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git /opt/Hunyuan3D-2 "
        "&& pip install --no-deps -e /opt/Hunyuan3D-2"
    )
    .env(
        {
            "HF_HOME": f"{STUDIO_MOUNT_PATH}/hf_cache",
            "TORCH_HOME": f"{STUDIO_MOUNT_PATH}/torch_cache",
            "U2NET_HOME": f"{STUDIO_MOUNT_PATH}/u2net_cache",
        }
    )
)

app = modal.App("studio-ai-3d-glb-generator")


@app.function(
    image=ai3d_image,
    gpu=["L4", "A10G"],
    cpu=4.0,
    memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=1800,
)
def generate_hero_glb_remote(
    name: str,
    image_bytes: bytes | None = None,
    prompt: str = "",
    steps: int = 35,
    octree_resolution: int = 256,
    target_faces: int = 45000,
    seed: int = 42,
) -> bytes:
    import io
    import time
    import torch
    import trimesh
    from PIL import Image
    from rembg import remove

    t0 = time.time()
    vol_root = Path(STUDIO_MOUNT_PATH)
    (vol_root / "hf_cache").mkdir(parents=True, exist_ok=True)
    ai_dir = vol_root / "ai_models"
    ai_dir.mkdir(parents=True, exist_ok=True)

    slug = name[:-4] if name.lower().endswith(".glb") else name
    out_glb = ai_dir / f"{slug}.glb"

    # 1. Obtain or synthesize clean studio hero reference image
    if image_bytes:
        raw_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    elif prompt.strip():
        from diffusers import AutoPipelineForText2Image

        print(f"[AI-3D] Synthesizing isolated studio reference image for prompt: {prompt!r}...", flush=True)
        sdxl = AutoPipelineForText2Image.from_pretrained(
            "stabilityai/sdxl-turbo",
            torch_dtype=torch.float16,
            variant="fp16",
        ).to("cuda")
        full_prompt = (
            f"{prompt.strip()}, single isolated 3D product/scientific hero object, centered 3/4 isometric studio view, "
            f"clean solid pure white background, crisp studio lighting, sharp focus, photorealistic, zero text"
        )
        gen = torch.Generator(device="cuda").manual_seed(int(seed))
        rgb = sdxl(prompt=full_prompt, num_inference_steps=4, guidance_scale=0.0, width=768, height=768, generator=gen).images[0]
        del sdxl
        torch.cuda.empty_cache()
        raw_img = rgb.convert("RGBA")
    else:
        raise ValueError("Provide either `image_bytes` (--image) or `prompt` (--prompt).")

    # 2. Clean alpha foreground isolation for artifact-free 3D reconstruction
    rgba_img = remove(raw_img)

    # 3. Run Hunyuan3D-2 DiT Flow-Matching Shape Generation -> Watertight High-Res Mesh
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

    print(f"[AI-3D] Running Hunyuan3D-2 ({steps} steps, octree={octree_resolution}) on {slug!r}...", flush=True)
    pipe_shape = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
        "tencent/Hunyuan3D-2",
        torch_dtype=torch.float16,
    )
    pipe_shape.to("cuda")

    gen = torch.Generator(device="cuda").manual_seed(int(seed))
    mesh = pipe_shape(
        image=rgba_img,
        num_inference_steps=int(steps),
        octree_resolution=int(octree_resolution),
        generator=gen,
    )[0]

    # 4. Clean & decimate if ultra-dense so Cycles BVH builds in <0.5s across 10 workers
    if isinstance(mesh, trimesh.Trimesh) and target_faces > 0 and len(mesh.faces) > target_faces:
        try:
            mesh = mesh.simplify_quadric_decimation(int(target_faces))
        except Exception:  # noqa: BLE001
            pass

    mesh.export(str(out_glb))
    studio_volume.commit()
    glb_data = out_glb.read_bytes()
    print(
        f"[AI-3D] Saved {out_glb} ({len(glb_data) / 1e6:.2f} MB) to '{STUDIO_VOLUME_NAME}' in {time.time() - t0:.1f}s!",
        flush=True,
    )
    return glb_data


@app.local_entrypoint()
def main(
    name: str,
    image: str = "",
    prompt: str = "",
    out: str = "",
    steps: int = 35,
    octree_resolution: int = 256,
    target_faces: int = 45000,
    seed: int = 42,
) -> None:
    img_bytes: bytes | None = None
    if image:
        img_path = Path(image).expanduser().resolve()
        if not img_path.is_file():
            raise FileNotFoundError(f"Reference image not found: {img_path}")
        img_bytes = img_path.read_bytes()
    elif not prompt.strip():
        raise SystemExit("Pass either --image <path.png> or --prompt 'detailed hero object description'.")

    glb_bytes = generate_hero_glb_remote.remote(
        name=name,
        image_bytes=img_bytes,
        prompt=prompt,
        steps=steps,
        octree_resolution=octree_resolution,
        target_faces=target_faces,
        seed=seed,
    )
    slug = name[:-4] if name.lower().endswith(".glb") else name
    out_path = Path(out).expanduser().resolve() if out else Path(f"{slug}.glb").resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(glb_bytes)
    print(f"Downloaded AI 3D hero asset ({len(glb_bytes) / 1e6:.2f} MB) -> {out_path}")
