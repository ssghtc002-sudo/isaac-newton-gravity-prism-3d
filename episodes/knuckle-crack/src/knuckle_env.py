"""
knuckle_env.py — Bespoke Moody Biomechanics Desk Studio & Recalibrated Macro Cutaway Lighting (V14)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Overhauled lighting calibration:
  - World ambient dropped to deep slate-obsidian (`Strength = 0.10`) so shadows stay velvety dark & sculptural.
  - Stage A & C (Unified 4K Human Character Stage at X=0, Beat 1 & Beat 6):
    Dark figured walnut desk (Z=0.76m), brushed steel caliper & brass tray props, recessed architectural
    slate backwall + softly glowing MRI lightbox, warm 4000K key light, crisp 8200K cyan rim light carving
    hands & shoulders cleanly off the dark wall, and a dedicated 0.42m softbox eye catchlight aimed at Z=1.31m.
  - Stage B (Full-Finger Macro Cutaway at X=+6.0m, Beats 2-5):
    Drastically recalibrated from blown-out 162 W down to sculpted 31.0 W directional macro lighting
    (12 W warm high-side key + 11 W cool surgical cyan rim + 4.5 W warm golden cavity backlight +
    3.5 W crisp specular-only bubble kicker) against a deep obsidian cyclorama -> ZERO whiteout!
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M

# Exported pure-data macro light spec so verify_framing.py can audit exposure wattage without bpy!
STAGE_B_LIGHTS_SPEC: tuple[tuple[str, float, tuple[float, float, float]], ...] = (
    ("Light_StageB_WarmKey", 12.0, (1.00, 0.82, 0.62)),
    ("Light_StageB_CyanRim", 11.0, (0.36, 0.88, 1.00)),
    ("Light_StageB_AmberCavity", 4.5, (1.00, 0.72, 0.28)),
    ("Light_StageB_BubbleKicker", 3.5, (0.80, 0.96, 1.00)),
)


def _link_mesh(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], col: bpy.types.Collection, smooth: bool = True) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _add_beveled_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    bevel_w: float = 0.004,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
    if bevel_w > 0.0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(center) @ rot_m, verts=tmp.verts)
    vm = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vm[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()


def _add_area_light(
    name: str,
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    rgb: tuple[float, float, float],
    size_x: float,
    size_y: float | None = None,
    diffuse_fac: float = 1.0,
    specular_fac: float = 1.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy = energy
    ldata.color = rgb
    ldata.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ldata.size = size_x
    if size_y is not None:
        ldata.size_y = size_y
    if hasattr(ldata, "diffuse_factor"):
        ldata.diffuse_factor = diffuse_fac
    if hasattr(ldata, "specular_factor"):
        ldata.specular_factor = specular_fac
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    if direction.length > 1e-6:
        lobj.rotation_mode = "QUATERNION"
        lobj.rotation_quaternion = direction.normalized().to_track_quat("-Z", "Y")
    col.objects.link(lobj)
    return lobj


def _setup_world_atmosphere() -> None:
    """Deep obsidian-slate studio ambient (0.10) preventing gray washout while preserving crisp rim contrast."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_KnuckleStudio")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.008, 0.014, 0.022, 1.0)
    bg.inputs["Strength"].default_value = 0.10
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_desk_stage_a(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    """Stage A & C (Beat 1 & Beat 6): Figured walnut desk, Vernier caliper, slate acoustic wall + MRI lightbox."""
    mat_walnut = M.make_3layer_pbr(
        "Mat_Env_DarkWalnut", (0.10, 0.056, 0.032), (0.048, 0.026, 0.015),
        rough_lo=0.28, rough_hi=0.52, coat=0.22, noise_scale=7.0, bump_scale=65.0, bump_strength=0.07,
    )
    mat_steel = M.make_3layer_pbr(
        "Mat_Env_BrushedSteel", (0.56, 0.60, 0.65), (0.36, 0.40, 0.44),
        rough_lo=0.18, rough_hi=0.36, metallic=0.92, coat=0.14, noise_scale=24.0, bump_scale=140.0, bump_strength=0.05,
    )
    mat_slate = M.make_3layer_pbr(
        "Mat_Env_SlateWall", (0.022, 0.030, 0.042), (0.012, 0.018, 0.026),
        rough_lo=0.68, rough_hi=0.90, noise_scale=5.0, bump_scale=42.0, bump_strength=0.06,
    )
    mat_brass = M.make_3layer_pbr(
        "Mat_Env_LampBrass", (0.70, 0.52, 0.22), (0.46, 0.32, 0.13),
        rough_lo=0.20, rough_hi=0.38, metallic=0.92, coat=0.16, noise_scale=18.0, bump_scale=95.0, bump_strength=0.04,
    )

    bm_desk = bmesh.new()
    # Walnut workbench placed cleanly in front of seated actor (`Y = -0.34..+0.08`, leaving room for knees/torso at Y=0.34!)
    _add_beveled_box(bm_desk, (0.0, -0.18, C.DESK_Z - 0.024), (1.90, 0.66, 0.048), mat_idx=0, bevel_w=0.005)
    _add_beveled_box(bm_desk, (0.0, -0.18, C.DESK_Z - 0.062), (1.80, 0.58, 0.028), mat_idx=1, bevel_w=0.003)
    for sx in (-0.82, 0.82):
        for sy in (-0.44, 0.06):
            _add_beveled_box(bm_desk, (sx, sy, 0.36), (0.048, 0.048, 0.72), mat_idx=1, bevel_w=0.004)
    # Studio floor & dark slate back wall + architectural horizontal slats
    _add_beveled_box(bm_desk, (0.0, 0.0, -0.02), (5.5, 4.5, 0.04), mat_idx=2, bevel_w=0.0)
    _add_beveled_box(bm_desk, (0.0, 1.50, 1.45), (4.6, 0.08, 3.0), mat_idx=2, bevel_w=0.0)
    for k in range(8):
        z_slat = 0.62 + k * 0.22
        _add_beveled_box(bm_desk, (0.0, 1.44, z_slat), (3.8, 0.032, 0.065), mat_idx=2, bevel_w=0.004)
    _link_mesh("Env_BiomechDeskStudio", bm_desk, [mat_walnut, mat_steel, mat_slate], col, smooth=True)

    # Tactile desk props (Vernier steel caliper + brass specimen tray resting flush on Z=DESK_Z!)
    bm_props = bmesh.new()
    _add_beveled_box(bm_props, (-0.34, -0.22, C.DESK_Z + 0.004), (0.21, 0.018, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.42, -0.24, C.DESK_Z + 0.004), (0.016, 0.062, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.36, -0.215, C.DESK_Z + 0.005), (0.042, 0.036, 0.009), mat_idx=0, bevel_w=0.0015, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (0.36, -0.20, C.DESK_Z + 0.006), (0.14, 0.095, 0.012), mat_idx=1, bevel_w=0.003, rot_deg=(0.0, 0.0, -14.0))
    _link_mesh("Env_DeskProps", bm_props, [mat_steel, mat_brass], col, smooth=True)

    # Softly glowing monochrome MRI Lightbox behind character left shoulder (clean studio depth & bokeh!)
    mat_mri = bpy.data.materials.new("Mat_Env_MRILightbox")
    mat_mri.use_nodes = True
    bsdf_mri = mat_mri.node_tree.nodes["Principled BSDF"]
    bsdf_mri.inputs["Base Color"].default_value = (0.18, 0.52, 0.68, 1.0)
    bsdf_mri.inputs["Emission Color"].default_value = (0.24, 0.72, 0.92, 1.0)
    bsdf_mri.inputs["Emission Strength"].default_value = 0.85
    bm_lb = bmesh.new()
    _add_beveled_box(bm_lb, (-0.54, 1.40, 1.38), (0.54, 0.036, 0.70), mat_idx=0, bevel_w=0.008)
    _add_beveled_box(bm_lb, (-0.54, 1.38, 1.38), (0.46, 0.012, 0.62), mat_idx=1, bevel_w=0.002)
    _link_mesh("Env_MRILightbox", bm_lb, [mat_steel, mat_mri], col, smooth=True)

    # V14 Sculpted Rembrandt Warm/Cool Portrait Lighting (ZERO flat front whiteout!):
    # 1. Warm 3900K 3/4 side-top Rembrandt key carving cheekbones, nose bridge, knuckles & woven sweater folds
    _add_area_light("Light_StageA_WarmKey", col, (0.94, -0.58, 1.74), (0.00, 0.10, 1.12), 36.0, (1.00, 0.80, 0.60), 0.58, 0.42)
    # 2. Crisp 8200K surgical ice-cyan rim light separating dark hair, shoulders & hands cleanly off slate wall
    _add_area_light("Light_StageA_CyanRim", col, (-0.86, 0.72, 1.64), (0.00, 0.14, 1.14), 42.0, (0.42, 0.86, 1.00), 0.48, 0.74)
    # 3. Restrained cool shadow fill preserving rich cheekbone & jaw sculpting
    _add_area_light("Light_StageA_SoftFill", col, (-0.82, -0.84, 1.18), (0.00, 0.08, 1.08), 5.5, (0.78, 0.88, 1.00), 0.72, 0.48)
    # 4. V14 0.42m Softbox Eye Catchlight (near-zero diffuse so it ONLY puts crisp life glints in eyes!)
    _add_area_light(
        "Light_StageA_EyeCatchlight", col, (0.18, -0.82, 1.38), C.ACTOR_EYES_WORLD,
        32.0, (0.98, 0.96, 0.94), 0.42, 0.42, diffuse_fac=0.04, specular_fac=1.90,
    )
    # 5. Beat 6 Clinical-Emerald Hero Uplift (0W during Beat 1 -> 14W subtle emerald glow on raised X-ray hands!)
    em_lobj = _add_area_light(
        "Light_Beat6_EmeraldGlow", col, (0.00, -0.58, 0.86), C.DUAL_STAGE_ORIGIN,
        0.0, (0.18, 0.96, 0.68), 0.62, 0.28, diffuse_fac=0.45, specular_fac=1.35,
    )
    for f, ew in ((1, 0.0), (1539, 0.0), (1552, 14.0), (total_frames, 14.0)):
        em_lobj.data.energy = ew
        em_lobj.data.keyframe_insert("energy", frame=f)


def _build_macro_stage_b(col: bpy.types.Collection) -> None:
    """Stage B (Beats 2-5): Deep obsidian macro chamber with sculpted 31W cinema exposure (ZERO whiteout!)."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_bg = M.make_3layer_pbr(
        "Mat_Env_MacroBackdrop", (0.006, 0.012, 0.020), (0.003, 0.007, 0.012),
        rough_lo=0.78, rough_hi=0.96, noise_scale=3.0, bump_scale=24.0, bump_strength=0.02,
    )
    bm = bmesh.new()
    _add_beveled_box(bm, (ox, oy + 1.45, oz), (3.4, 0.06, 3.4), mat_idx=0, bevel_w=0.0)
    _add_beveled_box(bm, (ox, oy, oz - 1.05), (3.4, 2.8, 0.06), mat_idx=0, bevel_w=0.0)
    _link_mesh("Env_MacroChamberBackdrop", bm, [mat_bg], col, smooth=True)

    # Recalibrated directional macro rig (31.0 W total — crisp trabecular bone shadows & sparkling golden fluid!)
    # 1. Warm high-side key carving bone pores, dorsal skin creases & crimson cutaway thickness
    _add_area_light("Light_StageB_WarmKey", col, (ox + 0.55, oy - 0.72, oz + 0.58), (ox, oy, oz), 12.0, (1.00, 0.82, 0.62), 0.38, 0.28)
    # 2. Cool surgical cyan rim light separating dorsal finger silhouette & wet cartilage rims from obsidian dark
    _add_area_light("Light_StageB_CyanRim", col, (ox - 0.62, oy + 0.45, oz + 0.55), (ox, oy, oz), 11.0, (0.36, 0.88, 1.00), 0.44, 0.30)
    # 3. Warm honey-amber backlight illuminating the golden synovial fluid cavity from behind
    _add_area_light("Light_StageB_AmberCavity", col, (ox, oy + 0.52, oz - 0.14), (ox, oy, oz), 4.5, (1.00, 0.72, 0.28), 0.30, 0.20, diffuse_fac=0.55, specular_fac=1.40)
    # 4. Crisp specular-only lower kicker for razor-sharp cavitation bubble catchlights (diffuse_fac=0.12!)
    _add_area_light("Light_StageB_BubbleKicker", col, (ox - 0.22, oy - 0.65, oz - 0.32), (ox, oy, oz), 3.5, (0.80, 0.96, 1.00), 0.26, 0.18, diffuse_fac=0.12, specular_fac=1.80)


def build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _setup_world_atmosphere()
    _build_desk_stage_a(col, total_frames=total_frames)
    _build_macro_stage_b(col)
