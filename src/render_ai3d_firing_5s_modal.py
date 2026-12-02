"""
render_ai3d_firing_5s_modal.py — 5-Second (150f @ 30fps, 720x1280) Cycles GPU Video
featuring the Hunyuan3D-2 Hero Tactical Character firing the Hunyuan3D-2 Glock 19 Gen 5
with PBR shading, 3 timed gunshots (muzzle flash, dynamic face lighting, recoil, brass
casing ejection, bullet streak, smoke puff), camera push-in/shake, and synced gunshot SFX.
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-ai-3d-firing-5s"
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
        "&& mkdir -p /root/.config/blender/5.3/extensions/user_default "
        "&& mv /tmp/mpfb2/src/mpfb /root/.config/blender/5.3/extensions/user_default/mpfb "
        "&& rm -rf /tmp/mpfb2",
        f"git clone --depth 1 -q {REPO_URL} /opt/newton_repo",
        f"curl -fSL --retry 3 {ASSET_URL} -o /tmp/mpfb_packs.zip "
        "&& mkdir -p /tmp/mpfb_packs "
        "&& unzip -q /tmp/mpfb_packs.zip -d /tmp/mpfb_packs "
        "&& rm -f /tmp/mpfb_packs.zip "
        "&& /opt/blender/blender --background --python-exit-code 1 "
        "--python /opt/newton_repo/src/install_mpfb_packs.py "
        "&& rm -rf /tmp/mpfb_packs",
    )
)

BLENDER_SCRIPT = r'''
import math
import bpy
from mathutils import Vector, Euler

FPS = 30
TOTAL_FRAMES = 150
SHOT_FRAMES = [46, 78, 108]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
scene.render.fps = FPS
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type != "CPU")

scene.cycles.samples = 16
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.45

scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = 0.05

# @zackdfilms Matte Teal Studio World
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
w_bg_cam.inputs["Color"].default_value = (0.014, 0.175, 0.240, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_ibl = wn.new("ShaderNodeBackground")
w_bg_ibl.inputs["Color"].default_value = (0.68, 0.76, 0.84, 1.0)
w_bg_ibl.inputs["Strength"].default_value = 0.40
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_ibl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg_cam.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

col = scene.collection


def make_tactical_char_mat():
    mat = bpy.data.materials.new("TacticalAgentMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    # Height-based zone coloring (boots -> tactical pants -> plate carrier -> warm skin head)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    elts = ramp.color_ramp.elements
    elts[0].position = 0.00
    elts[0].color = (0.04, 0.045, 0.055, 1.0)  # Combat boots
    elts[1].position = 0.22
    elts[1].color = (0.08, 0.10, 0.13, 1.0)    # Tactical cargo pants
    e2 = elts.new(0.54)
    e2.color = (0.055, 0.065, 0.075, 1.0)      # Plate carrier / vest
    e3 = elts.new(0.80)
    e3.color = (0.07, 0.08, 0.095, 1.0)        # Collar
    e4 = elts.new(0.83)
    e4.color = (0.48, 0.28, 0.19, 1.0)         # Warm skin face/neck
    e5 = elts.new(0.95)
    e5.color = (0.06, 0.045, 0.035, 1.0)       # Hair

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 180.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_glock_mat():
    mat = bpy.data.materials.new("GlockMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.062, 0.072, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.72
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.15

    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 320.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.001

    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def import_and_place(glb_path: str, name: str, target_height: float, mat):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    bpy.context.view_layer.update()
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in new_objs:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(mat)
            for v in o.bound_box:
                wv = o.matrix_world @ Vector(v)
                mins.x = min(mins.x, wv.x)
                mins.y = min(mins.y, wv.y)
                mins.z = min(mins.z, wv.z)
                maxs.x = max(maxs.x, wv.x)
                maxs.y = max(maxs.y, wv.y)
                maxs.z = max(maxs.z, wv.z)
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
    return root


char_mat = make_tactical_char_mat()
glock_mat = make_glock_mat()

char_root = import_and_place("/mnt/studio_cache/ai_models/hero_tactical_character.glb", "HeroCharacter", 1.80, char_mat)
char_root.location = (-0.18, 0.0, 0.0)
char_root.rotation_euler = (0.0, 0.0, math.radians(-22.0))

# Place Glock 19 raised in tactical firing position beside/ahead of agent's right shoulder/arm
gun_pivot = bpy.data.objects.new("GunPivot", None)
col.objects.link(gun_pivot)
gun_pivot.location = (0.28, -0.34, 1.36)
gun_pivot.rotation_euler = (0.0, 0.0, math.radians(-18.0))

gun_root = import_and_place("/mnt/studio_cache/ai_models/glock19_gen5.glb", "Glock19", 0.16, glock_mat)
gun_root.parent = gun_pivot
gun_root.location = (0.0, 0.0, -0.08)
gun_root.rotation_euler = (0.0, 0.0, math.radians(0.0))

# Muzzle flash cone + dynamic flash light parented to gun_pivot (pointing +X)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.055, radius2=0.004, depth=0.22, location=(0.24, 0.0, 0.045), rotation=(0.0, math.radians(90.0), 0.0))
flash_obj = bpy.context.active_object
flash_obj.name = "MuzzleFlash"
flash_obj.parent = gun_pivot
flash_mat = bpy.data.materials.new("MuzzleFlashMat")
flash_mat.use_nodes = True
f_nt = flash_mat.node_tree
f_nt.nodes.clear()
f_out = f_nt.nodes.new("ShaderNodeOutputMaterial")
f_em = f_nt.nodes.new("ShaderNodeEmission")
f_em.inputs["Color"].default_value = (1.0, 0.45, 0.08, 1.0)
f_em.inputs["Strength"].default_value = 38.0
f_nt.links.new(f_em.outputs["Emission"], f_out.inputs["Surface"])
flash_obj.data.materials.append(flash_mat)

flash_light_data = bpy.data.lights.new("FlashLight", type="POINT")
flash_light_data.energy = 0.0
flash_light_data.color = (1.0, 0.58, 0.22)
flash_light_data.shadow_soft_size = 0.08
flash_light = bpy.data.objects.new("FlashLight", flash_light_data)
col.objects.link(flash_light)
flash_light.parent = gun_pivot
flash_light.location = (0.28, -0.05, 0.05)

# Bullet streak + Brass casing pools (1 per shot)
brass_mat = bpy.data.materials.new("BrassMat")
brass_mat.use_nodes = True
b_bsdf = brass_mat.node_tree.nodes["Principled BSDF"]
b_bsdf.inputs["Base Color"].default_value = (0.95, 0.74, 0.28, 1.0)
b_bsdf.inputs["Metallic"].default_value = 1.0
b_bsdf.inputs["Roughness"].default_value = 0.16

bullet_mat = bpy.data.materials.new("BulletStreakMat")
bullet_mat.use_nodes = True
bl_nt = bullet_mat.node_tree
bl_nt.nodes.clear()
bl_out = bl_nt.nodes.new("ShaderNodeOutputMaterial")
bl_em = bl_nt.nodes.new("ShaderNodeEmission")
bl_em.inputs["Color"].default_value = (1.0, 0.78, 0.35, 1.0)
bl_em.inputs["Strength"].default_value = 22.0
bl_nt.links.new(bl_em.outputs["Emission"], bl_out.inputs["Surface"])

casings = []
bullets = []
for idx in range(len(SHOT_FRAMES)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0055, depth=0.022, location=(0, 0, -5))
    c = bpy.context.active_object
    c.name = f"BrassCasing_{idx}"
    c.data.materials.append(brass_mat)
    casings.append(c)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0045, depth=0.18, location=(0, 0, -5), rotation=(0.0, math.radians(90.0), 0.0))
    b = bpy.context.active_object
    b.name = f"BulletStreak_{idx}"
    b.data.materials.append(bullet_mat)
    bullets.append(b)

# Studio floor
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("StudioFloor")
fmat.use_nodes = True
fbsdf = fmat.node_tree.nodes["Principled BSDF"]
fbsdf.inputs["Base Color"].default_value = (0.024, 0.088, 0.118, 1.0)
fbsdf.inputs["Roughness"].default_value = 0.38
floor.data.materials.append(fmat)


def add_area_light(name, loc, rot_deg, energy, size, color):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    col.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo


add_area_light("KeyLight", (2.0, -2.5, 2.7), (54, 0, 36), 340.0, 1.6, (1.0, 0.94, 0.86))
add_area_light("FillLight", (-2.6, -1.8, 1.8), (68, 0, -52), 115.0, 2.2, (0.76, 0.88, 1.0))
add_area_light("RimLight", (-0.6, 2.5, 2.6), (124, 0, 14), 240.0, 1.4, (0.82, 0.94, 1.0))

# Camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 52.0
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = 2.65
cam_data.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("Cam", cam_data)
col.objects.link(cam)
scene.camera = cam

# Animate all 150 frames deterministically!
for f in range(1, TOTAL_FRAMES + 1):
    t = (f - 1) / FPS

    # Recoil impulse from all shots
    recoil = 0.0
    flash_on = False
    for sf in SHOT_FRAMES:
        dt = f - sf
        if 0 <= dt <= 1:
            flash_on = True
        if 0 <= dt <= 14:
            # Fast kick up, damped settle
            recoil += math.exp(-0.28 * dt) * math.sin(min(1.0, (dt + 0.5) / 2.2) * math.pi * 0.5)

    # Character subtle breathing + recoil kickback
    breath = math.sin(t * 2.4) * 0.008
    char_root.location = (-0.18 - recoil * 0.025, 0.0 + recoil * 0.015, breath)
    char_root.rotation_euler = (math.radians(-recoil * 3.5), 0.0, math.radians(-22.0 + math.sin(t * 1.1) * 1.2))
    char_root.keyframe_insert("location", frame=f)
    char_root.keyframe_insert("rotation_euler", frame=f)

    # Gun recoil kick (pitch up + slide back)
    gun_pivot.location = (0.28 - recoil * 0.045, -0.34 + recoil * 0.015, 1.36 + breath + recoil * 0.025)
    gun_pivot.rotation_euler = (0.0, math.radians(-recoil * 18.0), math.radians(-18.0))
    gun_pivot.keyframe_insert("location", frame=f)
    gun_pivot.keyframe_insert("rotation_euler", frame=f)

    # Muzzle flash visibility & dynamic orange light
    flash_scale = (1.15, 1.0, 1.0) if flash_on else (0.0001, 0.0001, 0.0001)
    flash_obj.scale = flash_scale
    flash_obj.keyframe_insert("scale", frame=f)
    flash_light_data.energy = 1600.0 if flash_on else 0.0
    flash_light_data.keyframe_insert("energy", frame=f)

    # Brass casings & bullet streaks
    for idx, sf in enumerate(SHOT_FRAMES):
        dt = f - sf
        c = casings[idx]
        b = bullets[idx]
        if 0 <= dt <= 28:
            tau = dt / FPS
            c.location = (
                0.34 - tau * 0.45,
                -0.38 - tau * 0.85,
                1.42 + tau * 1.35 - 0.5 * 9.8 * tau * tau,
            )
            c.rotation_euler = (tau * 22.0, tau * 16.0, tau * 12.0)
        else:
            c.location = (0.0, 0.0, -5.0)
        c.keyframe_insert("location", frame=f)
        c.keyframe_insert("rotation_euler", frame=f)

        if 0 <= dt <= 4:
            b.location = (0.55 + dt * 0.65, -0.36 - dt * 0.21, 1.40)
            b.rotation_euler = (0.0, math.radians(90.0), math.radians(-18.0))
        else:
            b.location = (0.0, 0.0, -5.0)
        b.keyframe_insert("location", frame=f)

    # Camera smooth push-in + subtle orbit + recoil shake
    p = (f - 1) / (TOTAL_FRAMES - 1)
    shake_x = math.sin(f * 2.7) * recoil * 0.018
    shake_z = math.cos(f * 3.3) * recoil * 0.022
    cam_loc = Vector((
        0.10 + 0.18 * p + shake_x,
        -2.75 + 0.42 * p,
        1.18 + 0.08 * p + shake_z,
    ))
    target = Vector((0.06, -0.10, 1.22))
    cam.location = cam_loc
    cam.rotation_euler = (target - cam_loc).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

scene.render.filepath = "/tmp/frames/frame_"
bpy.ops.render.render(animation=True)
print("RENDER_5S_COMPLETE")
'''


@app.function(
    image=studio_image,
    gpu=["L40S", "A100-40GB", "L4", "A10G"],
    cpu=4.0,
    memory=8192,
    timeout=900,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
)
def render_5s_video_remote() -> bytes:
    import math
    import random
    import struct
    import subprocess
    import wave

    Path("/tmp/frames").mkdir(parents=True, exist_ok=True)
    script_path = Path("/tmp/render_ai3d_firing_5s.py")
    script_path.write_text(BLENDER_SCRIPT, encoding="utf-8")

    subprocess.run(
        ["/opt/blender/blender", "--background", "--python-exit-code", "1", "--python", str(script_path)],
        check=True,
    )

    # Synthesize punchy 5.0s stereo gunshot + brass-clink + studio room-tone WAV (48 kHz)
    sr = 48000
    dur = 5.0
    n_samples = int(sr * dur)
    shot_times = [45 / 30.0, 77 / 30.0, 107 / 30.0]
    rng = random.Random(42)

    buf_l = [0.0] * n_samples
    buf_r = [0.0] * n_samples

    # Subtle room tone
    for i in range(n_samples):
        rt = (rng.random() * 2.0 - 1.0) * 0.004
        buf_l[i] = rt
        buf_r[i] = rt

    # Add 3 booming 9mm gunshots + shell casing clinks
    for st in shot_times:
        start_i = int(st * sr)
        shot_len = int(0.45 * sr)
        for k in range(shot_len):
            idx = start_i + k
            if idx >= n_samples:
                break
            t = k / sr
            # Sub punch (58 Hz) + sharp crack noise + metallic slide clack
            sub = math.sin(2.0 * math.pi * (58.0 * math.exp(-t * 10.0)) * t) * math.exp(-t * 14.0) * 0.72
            crack = (rng.random() * 2.0 - 1.0) * math.exp(-t * 28.0) * 0.90
            tail = (rng.random() * 2.0 - 1.0) * math.exp(-t * 7.5) * 0.22
            sig = sub + crack + tail
            buf_l[idx] += sig * 0.92
            buf_r[idx] += sig * 1.00

        # Brass clink 0.55s after shot
        clink_i = int((st + 0.55) * sr)
        for k in range(int(0.12 * sr)):
            idx = clink_i + k
            if idx >= n_samples:
                break
            t = k / sr
            clink = (math.sin(2 * math.pi * 4420 * t) + 0.6 * math.sin(2 * math.pi * 6890 * t)) * math.exp(-t * 38.0) * 0.14
            buf_l[idx] += clink * 0.5
            buf_r[idx] += clink * 1.0

    wav_path = "/tmp/gunshots_5s.wav"
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for l_val, r_val in zip(buf_l, buf_r):
            lv = max(-1.0, min(1.0, l_val))
            rv = max(-1.0, min(1.0, r_val))
            frames.extend(struct.pack("<hh", int(lv * 31000), int(rv * 31000)))
        wf.writeframes(bytes(frames))

    mp4_path = "/tmp/ai3d_character_firing_5s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", "30",
            "-i", "/tmp/frames/frame_%04d.png",
            "-i", wav_path,
            "-c:v", "libx264",
            "-profile:v", "high",
            "-crf", "16",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "320k",
            "-ar", "48000",
            "-shortest",
            "-movflags", "+faststart",
            mp4_path,
        ],
        check=True,
    )
    return Path(mp4_path).read_bytes()


@app.local_entrypoint()
def main(out: str = "ai3d_character_firing_5s.mp4") -> None:
    mp4_bytes = render_5s_video_remote.remote()
    out_path = Path(out).resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"Saved 5s video -> {out_path} ({len(mp4_bytes) / 1e6:.2f} MB)")
