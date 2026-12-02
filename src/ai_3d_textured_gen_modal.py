"""
ai_3d_textured_gen_modal.py — Full Textured AAA 3D `.glb` Generator on Modal GPU
Runs Tencent `Hunyuan3D-2` (Shape DiT + `Hunyuan3DPaintPipeline` Multi-View PBR Texture Synthesis)
on Modal A100-40GB / L40S GPUs and caches full textured `.glb` meshes in `studio-cc0-volume`.
"""
from __future__ import annotations

from pathlib import Path
import modal

STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

ai3d_paint_image = (
    modal.Image.from_registry("nvidia/cuda:12.4.1-devel-ubuntu22.04", add_python="3.11")
    .apt_install(
        "build-essential",
        "ca-certificates",
        "clang",
        "curl",
        "git",
        "libegl1",
        "libgl1",
        "libglib2.0-0",
        "libgomp1",
        "libxrender1",
        "ninja-build",
    )
    .pip_install(
        "torch==2.6.0",
        "torchvision==0.21.0",
        "diffusers>=0.31.0",
        "transformers==4.46.3",
        "accelerate>=1.1.0",
        "huggingface_hub>=0.26.0",
        "rembg[gpu]>=2.0.59",
        "onnxruntime-gpu>=1.19.0",
        "trimesh>=4.5.0",
        "pygltflib>=1.16.0",
        "pymeshlab",
        "xatlas",
        "pybind11",
        "einops",
        "omegaconf",
        "pillow",
        "scipy",
        "scikit-image",
        "opencv-python-headless",
        "pyyaml",
        "tqdm",
        "ninja",
        "setuptools",
        "wheel",
        "cython",
    )
    .run_commands(
        "git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git /opt/Hunyuan3D-2 "
        "&& pip install --no-deps -e /opt/Hunyuan3D-2 "
        "&& (cd /opt/Hunyuan3D-2/hy3dgen/texgen/custom_rasterizer "
        "&& TORCH_CUDA_ARCH_LIST='8.0;8.6;8.9;9.0' pip install --no-build-isolation .) "
        "&& (cd /opt/Hunyuan3D-2/hy3dgen/texgen/differentiable_renderer "
        "&& python3 setup.py install)"
    )
    .pip_install("diffusers==0.31.0", "huggingface_hub==0.27.1")
    .env(
        {
            "HF_HOME": f"{STUDIO_MOUNT_PATH}/hf_cache",
            "TORCH_HOME": f"{STUDIO_MOUNT_PATH}/torch_cache",
            "U2NET_HOME": f"{STUDIO_MOUNT_PATH}/u2net_cache",
        }
    )
)

app = modal.App("studio-ai-3d-textured-glb-generator")


@app.function(
    image=ai3d_paint_image,
    gpu=["L40S", "A100-40GB"],
    cpu=4.0,
    memory=24576,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=1800,
)
def generate_textured_glb_remote(
    name: str,
    image_bytes: bytes,
    steps: int = 35,
    octree_resolution: int = 320,
    target_faces: int = 35000,
    seed: int = 42,
) -> bytes:
    import gc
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

    raw_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    rgba_img = remove(raw_img)

    # 1. Stage 1: Hunyuan3D-2 High-Res Shape Generation
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

    print(f"[AI-3D Paint] Stage 1: Shape DiT ({steps} steps, octree={octree_resolution}) for {slug!r}...", flush=True)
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

    del pipe_shape
    gc.collect()
    torch.cuda.empty_cache()

    # Clean & decimate mesh cleanly before UV unwrap + multi-view texture painting
    if isinstance(mesh, trimesh.Trimesh) and target_faces > 0 and len(mesh.faces) > target_faces:
        try:
            import pymeshlab

            ms = pymeshlab.MeshSet()
            ms.add_mesh(pymeshlab.Mesh(vertex_matrix=mesh.vertices, face_matrix=mesh.faces))
            ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target_faces))
            m = ms.current_mesh()
            mesh = trimesh.Trimesh(vertices=m.vertex_matrix(), faces=m.face_matrix(), process=False)
            print(f"[AI-3D Paint] Decimated cleanly via pymeshlab -> {len(mesh.faces)} faces", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[AI-3D Paint] Decimation fallback ({exc})", flush=True)

    # 2. Stage 2: Hunyuan3D-2 Paint (Multi-View Diffusion + Differentiable Texture Baking!)
    from hy3dgen.texgen import Hunyuan3DPaintPipeline

    print(f"[AI-3D Paint] Stage 2: Hunyuan3DPaintPipeline texture synthesis for {slug!r}...", flush=True)
    pipe_paint = Hunyuan3DPaintPipeline.from_pretrained("tencent/Hunyuan3D-2")
    textured_mesh = pipe_paint(mesh, image=rgba_img)

    del pipe_paint
    gc.collect()
    torch.cuda.empty_cache()

    textured_mesh.export(str(out_glb))
    studio_volume.commit()
    glb_data = out_glb.read_bytes()
    print(
        f"[AI-3D Paint] Saved TEXTURED {out_glb} ({len(glb_data) / 1e6:.2f} MB) in {time.time() - t0:.1f}s!",
        flush=True,
    )
    return glb_data


@app.local_entrypoint()
def main(
    name: str,
    image: str,
    out: str = "",
    steps: int = 35,
    octree_resolution: int = 320,
    target_faces: int = 35000,
    seed: int = 42,
) -> None:
    img_path = Path(image).expanduser().resolve()
    if not img_path.is_file():
        raise FileNotFoundError(f"Reference image not found: {img_path}")
    glb_bytes = generate_textured_glb_remote.remote(
        name=name,
        image_bytes=img_path.read_bytes(),
        steps=steps,
        octree_resolution=octree_resolution,
        target_faces=target_faces,
        seed=seed,
    )
    slug = name[:-4] if name.lower().endswith(".glb") else name
    out_path = Path(out).expanduser().resolve() if out else Path(f"{slug}.glb").resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(glb_bytes)
    print(f"Downloaded TEXTURED AI-3D GLB ({len(glb_bytes) / 1e6:.2f} MB) -> {out_path}")
