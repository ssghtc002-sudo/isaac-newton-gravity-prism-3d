"""
render_aaa_textured_showcase_modal.py — Full HD (1920x1080) Dark Dramatic Tactical Warehouse Turnaround
rendering the Hunyuan3D-2-Paint TEXTURED AAA Tactical Operator + Suppressed AR-15 `.glb` models
in a 3-angle showcase matching the user's AAA Modular Soldier reference!
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-aaa-textured-showcase"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Exact byte-for-byte warm-cached Blender 5.3.0 studio image!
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
import bpy
import bmesh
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

scene.cycles.samples = 64
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.015
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = 0.15

# Dark Dramatic Tactical Armory / Warehouse World (matches AAA Soldier reference mood!)
world = bpy.data.worlds.new("DarkArmoryWorld")
scene.world = world
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.008, 0.011, 0.016, 1.0)
w_bg.inputs["Strength"].default_value = 0.25
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

col = scene.collection


def _enhance_textured_materials(objs, roughness_floor=0.58, bump_strength=0.14):
    """Preserve 100% of Hunyuan3D-2 Paint Albedo texture while adding realistic micro-bump & calibrated roughness!"""
    for o in objs:
        if o.type != "MESH" or o.data is None:
            continue
        for mat in o.data.materials:
            if mat is None or mat.node_tree is None:
                continue
            nt = mat.node_tree
            for n in nt.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    if not n.inputs["Roughness"].is_linked:
                        n.inputs["Roughness"].default_value = roughness_floor
                    if "Specular IOR Level" in n.inputs:
                        n.inputs["Specular IOR Level"].default_value = 0.36
                    if "Sheen Weight" in n.inputs and roughness_floor > 0.45:
                        n.inputs["Sheen Weight"].default_value = 0.14
                    if not n.inputs["Normal"].is_linked:
                        tc = nt.nodes.new("ShaderNodeTexCoord")
                        noise = nt.nodes.new("ShaderNodeTexNoise")
                        noise.inputs["Scale"].default_value = 260.0
                        noise.inputs["Detail"].default_value = 8.0
                        bump = nt.nodes.new("ShaderNodeBump")
                        bump.inputs["Strength"].default_value = bump_strength
                        bump.inputs["Distance"].default_value = 0.0012
                        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
                        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
                        nt.links.new(bump.outputs["Normal"], n.inputs["Normal"])


def import_normalized(glb_path: str, name: str, target_height: float, loc, rot_deg, roughness_floor=0.62, bump_strength=0.14):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    _enhance_textured_materials(new_objs, roughness_floor=roughness_floor, bump_strength=bump_strength)

    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    bpy.context.view_layer.update()
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in new_objs:
        if o.type == "MESH":
            for v in o.bound_box:
                wv = o.matrix_world @ Vector(v)
                mins = Vector((min(mins.x, wv.x), min(mins.y, wv.y), min(mins.z, wv.z)))
                maxs = Vector((max(maxs.x, wv.x), max(maxs.y, wv.y), max(maxs.z, wv.z)))
        if o.parent is None:
            o.parent = root

    h = max(0.001, maxs.z - mins.z)
    s = target_height / h
    cx = 0.5 * (mins.x + maxs.x)
    cy = 0.5 * (mins.y + maxs.y)
    for o in new_objs:
        if o.parent == root:
            o.location = (o.location.x - cx, o.location.y - cy, o.location.z - mins.z)
    root.scale = (s, s, s)
    root.location = loc
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return root


# 3-Angle AAA Turnaround Layout (Left 3/4, Center Front Hero, Right 3/4) + Suppressed AR-15 Showcase!
op_glb = "/mnt/studio_cache/ai_models/aaa_tactical_operator_textured.glb"
ar_glb = "/mnt/studio_cache/ai_models/aaa_suppressed_ar15_textured.glb"

import_normalized(op_glb, "Operator_Center", 1.82, (0.00, 0.00, 0.0), (0.0, 0.0, 0.0), roughness_floor=0.64, bump_strength=0.14)
import_normalized(op_glb, "Operator_Left34", 1.82, (-0.98, 0.22, 0.0), (0.0, 0.0, 48.0), roughness_floor=0.64, bump_strength=0.14)
import_normalized(op_glb, "Operator_Right34", 1.82, (+0.98, 0.22, 0.0), (0.0, 0.0, -48.0), roughness_floor=0.64, bump_strength=0.14)

# Place Textured Suppressed AR-15 hero carbine diagonally across center operator chest + foreground display
import_normalized(ar_glb, "AR15_CenterHero", 0.34, (0.04, -0.26, 0.96), (0.0, -18.0, 8.0), roughness_floor=0.34, bump_strength=0.08)

# Dark concrete armory floor + subtle distant background warehouse pallet racks (depth & scale!)
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("ArmoryConcrete")
fbsdf = fmat.node_tree.nodes["Principled BSDF"]
fbsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.024, 1.0)
fbsdf.inputs["Roughness"].default_value = 0.42
floor.data.materials.append(fmat)

rack_mat = bpy.data.materials.new("RackSteel")
rbsdf = rack_mat.node_tree.nodes["Principled BSDF"]
rbsdf.inputs["Base Color"].default_value = (0.14, 0.03, 0.02, 1.0)
rbsdf.inputs["Metallic"].default_value = 0.65
rbsdf.inputs["Roughness"].default_value = 0.48

crate_mat = bpy.data.materials.new("WoodCrate")
cbsdf = crate_mat.node_tree.nodes["Principled BSDF"]
cbsdf.inputs["Base Color"].default_value = (0.12, 0.085, 0.048, 1.0)
cbsdf.inputs["Roughness"].default_value = 0.85

for side_x in (-2.4, +2.4):
    for sz in (0.0, 1.0, 2.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side_x, 2.2, sz + 0.05), scale=(0.9, 1.6, 0.08))
        b = bpy.context.active_object
        b.data.materials.append(rack_mat)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side_x, 2.2, sz + 0.40), scale=(0.65, 0.85, 0.55))
        cr = bpy.context.active_object
        cr.data.materials.append(crate_mat)


def add_area_light(name, loc, target, energy, size, size_y=None, color=(1.0, 1.0, 1.0), spread_deg=85.0):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y
    else:
        ld.shape = "DISK"
        ld.size = size
    ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    col.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo


# Dramatic Dark-Studio Rim-Lit 3-Point Armory Lighting (matches AAA Modular Soldier showcase!)
add_area_light("Key_OverheadSoft", (0.2, -2.6, 2.8), (0.0, 0.0, 1.15), 240.0, 2.4, 1.2, (1.0, 0.95, 0.88), spread_deg=75.0)
add_area_light("Fill_SubtleCool", (-2.2, -2.0, 1.5), (0.0, 0.0, 1.10), 42.0, 2.0, None, (0.72, 0.84, 1.0), spread_deg=105.0)
add_area_light("Rim_LeftEdge", (-2.4, 1.6, 2.1), (-0.5, 0.0, 1.25), 220.0, 1.2, 2.0, (0.76, 0.88, 1.0), spread_deg=65.0)
add_area_light("Rim_RightEdge", (+2.4, 1.6, 2.1), (+0.5, 0.0, 1.25), 220.0, 1.2, 2.0, (1.0, 0.88, 0.74), spread_deg=65.0)
add_area_light("Warehouse_WarmAccentL", (-2.8, 1.8, 1.6), (-2.2, 2.2, 1.0), 65.0, 0.8, None, (1.0, 0.45, 0.15), spread_deg=70.0)
add_area_light("Warehouse_WarmAccentR", (+2.8, 1.8, 1.6), (+2.2, 2.2, 1.0), 45.0, 0.8, None, (0.35, 0.65, 1.0), spread_deg=70.0)

cam_data = bpy.data.cameras.new("Showcase_Cam")
cam_data.lens = 50.0
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = 3.25
cam_data.dof.aperture_fstop = 4.0
cam_data.dof.aperture_blades = 6
cam = bpy.data.objects.new("Showcase_Cam", cam_data)
col.objects.link(cam)
scene.camera = cam

cam_loc = Vector((0.0, -3.25, 1.28))
cam_tgt = Vector((0.0, 0.0, 1.18))
cam.location = cam_loc
cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

scene.render.filepath = "/tmp/aaa_textured_showcase_1080p.png"
bpy.ops.render.render(write_still=True)
print("AAA_TEXTURED_SHOWCASE_DONE", flush=True)
'''


@app.function(
    image=studio_image,
    gpu=["L40S", "A100-40GB", "L4", "A10G"],
    cpu=4.0,
    memory=8192,
    timeout=600,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
)
def render_aaa_showcase_remote() -> bytes:
    import subprocess

    script_path = Path("/tmp/render_aaa_textured_showcase.py")
    script_path.write_text(BLENDER_SCRIPT, encoding="utf-8")
    subprocess.run(
        ["/opt/blender/blender", "--background", "--python-exit-code", "1", "--python", str(script_path)],
        check=True,
    )
    return Path("/tmp/aaa_textured_showcase_1080p.png").read_bytes()


@app.local_entrypoint()
def main(out: str = "aaa_textured_showcase_1080p.png") -> None:
    png_bytes = render_aaa_showcase_remote.remote()
    out_path = Path(out).resolve()
    out_path.write_bytes(png_bytes)
    print(f"Saved AAA Textured Showcase -> {out_path} ({len(png_bytes) / 1e6:.2f} MB)")
