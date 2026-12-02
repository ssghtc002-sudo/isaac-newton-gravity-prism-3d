"""
render_ai3d_showcase_modal.py — Render a Cycles OPTIX Studio Showcase Frame on Modal GPU
importing the freshly generated Hunyuan3D-2 `.glb` Hero Character & Glock 19 Gen 5 from `studio-cc0-volume`.
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-ai-3d-showcase-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Exact byte-for-byte match with warm-cached studio image!
studio_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ca-certificates",
        "curl",
        "ffmpeg",
        "fontconfig",
        "git",
        "libass9",
        "libegl1",
        "libgl1",
        "libgomp1",
        "libsm6",
        "libxfixes3",
        "libxi6",
        "libxkbcommon0",
        "libxrender1",
        "libxxf86vm1",
        "unzip",
        "xorg",
        "xz-utils",
        "zip",
    )
    .env(
        {
            "HOME": "/root",
            "CYCLES_BACKEND": "CUDA",
            "OIDN_GPU": "0",
            "BLENDER_THREADS": "4",
            "OMP_NUM_THREADS": "4",
        }
    )
    .run_commands(
        "curl -fSL --retry 3 https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz -o /tmp/blender.tar.xz "
        "&& mkdir -p /opt/blender "
        "&& tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 "
        "&& rm -f /tmp/blender.tar.xz",
        "git clone --depth 1 -q https://github.com/makehumancommunity/mpfb2.git /tmp/mpfb2 "
        "&& (cd /tmp/mpfb2/src && zip -qr /tmp/mpfb.zip mpfb) "
        "&& /opt/blender/blender -b --command extension install-file -r user_default -e /tmp/mpfb.zip "
        "&& rm -rf /tmp/mpfb2 /tmp/mpfb.zip",
    )
    .run_commands(
        f"git clone --depth 1 {REPO_URL} /opt/newton_repo "
        f"&& mkdir -p /tmp/mpfb_packs "
        f"&& curl -fSL --retry 3 '{ASSET_URL}' -o /tmp/mpfb_packs/mpfb_newton_v8_4k_assets.zip "
        "&& MPFB_PACKS_DIR=/tmp/mpfb_packs /opt/blender/blender --background --python-exit-code 1 "
        "--python /opt/newton_repo/src/install_mpfb_packs.py "
        "&& rm -rf /tmp/mpfb_packs",
    )
)

BLENDER_SCRIPT = r'''
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type != "CPU")

scene.cycles.samples = 48
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 6
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = 0.0

# Self-contained @zackdfilms matte teal studio world (Camera = #227e92, IBL = clean neutral studio)
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_mix = wn.new("ShaderNodeMixShader")
w_lp = wn.new("ShaderNodeLightPath")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.016, 0.210, 0.286, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_ibl = wn.new("ShaderNodeBackground")
w_bg_ibl.inputs["Color"].default_value = (0.72, 0.78, 0.84, 1.0)
w_bg_ibl.inputs["Strength"].default_value = 0.45
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_ibl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg_cam.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

col = scene.collection

def import_and_place(glb_path: str, name: str, target_height: float, loc: tuple[float, float, float], rot_z_deg: float):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    for o in new_objs:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    # Measure world bbox
    pts = []
    for o in new_objs:
        if o.type == "MESH":
            for b in o.bound_box:
                pts.append(o.matrix_world @ Vector(b))
    if pts:
        min_z = min(p.z for p in pts)
        max_z = max(p.z for p in pts)
        cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
        cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
        h = max(1e-4, max_z - min_z)
        s = target_height / h
        root.scale = (s, s, s)
        root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        root.location = (loc[0] - cx * s, loc[1] - cy * s, loc[2] - min_z * s)
    return root

char_glb = "/mnt/studio_cache/ai_models/hero_tactical_character.glb"
gun_glb = "/mnt/studio_cache/ai_models/glock19_gen5.glb"

import_and_place(char_glb, "AI_Hero_Character", target_height=1.80, loc=(-0.36, 0.0, 0.0), rot_z_deg=-12.0)
import_and_place(gun_glb, "AI_Glock19_Hero", target_height=0.42, loc=(0.50, -0.15, 0.92), rot_z_deg=-18.0)

# Matte studio floor pedestal
bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Mat_StudioFloor")
bsdf = fmat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.014, 0.145, 0.200, 1.0)
bsdf.inputs["Roughness"].default_value = 0.42
floor.data.materials.append(fmat)

def add_area(name, loc, tgt, energy, size, rgb=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = rgb
    ld.size = size
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

add_area("Key", (-1.8, -2.4, 2.3), (0.0, 0.0, 1.0), 220.0, 1.4, (1.0, 0.93, 0.85))
add_area("Fill", (2.2, -2.0, 1.4), (0.0, 0.0, 0.9), 75.0, 1.8, (0.78, 0.90, 1.0))
add_area("Rim", (0.8, 2.2, 2.4), (0.0, 0.0, 1.1), 180.0, 1.2, (0.82, 0.95, 1.0))

cam_data = bpy.data.cameras.new("Showcase_Cam")
cam_data.lens = 55.0
cam_obj = bpy.data.objects.new("Showcase_Cam", cam_data)
col.objects.link(cam_obj)
cam_pos = Vector((0.05, -2.95, 1.08))
cam_tgt = Vector((0.05, 0.0, 0.96))
cam_obj.location = cam_pos
cam_obj.rotation_euler = (cam_tgt - cam_pos).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam_obj

scene.render.filepath = "/tmp/ai3d_showcase.png"
bpy.ops.render.render(write_still=True)
'''


@app.function(
    image=studio_image,
    gpu=["L4", "A10G"],
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=600,
)
def render_showcase_remote() -> bytes:
    import subprocess

    studio_volume.reload()
    script_path = Path("/tmp/render_ai3d_showcase.py")
    script_path.write_text(BLENDER_SCRIPT, encoding="utf-8")
    subprocess.run(
        ["/opt/blender/blender", "--background", "--python-exit-code", "1", "--python", str(script_path)],
        check=True,
    )
    return Path("/tmp/ai3d_showcase.png").read_bytes()


@app.local_entrypoint()
def main(out: str = "ai3d_character_and_gun_showcase.png") -> None:
    png_bytes = render_showcase_remote.remote()
    out_path = Path(out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(png_bytes)
    print(f"Saved Modal Cycles AI-3D showcase frame ({len(png_bytes) / 1e6:.2f} MB) -> {out_path}")
