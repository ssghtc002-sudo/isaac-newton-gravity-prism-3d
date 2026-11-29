"""
knuckle_env.py — Bespoke Moody Biomechanics Desk Studio & Macro Optical Chambers (V14 Unique DNA)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Completely unique color & spatial signature (ZERO recycled aviation/city templates!):
  - Stage A (Beat 1, X=0): Dark figured walnut biomechanics workbench (Z=0.76m), beveled machined-steel
    Vernier caliper + glass specimen vial props, recessed warm 3900K architectural desk lamp key light,
    crisp 8200K surgical ice-cyan rim light, grounded contact shadows, and a softly glowing monochrome
    MRI lightbox on the slate back wall melting into creamy f/2.1 bokeh.
  - Stage B (Beats 2-5, X=+6.0m): Deep obsidian-teal anatomical macro optical chamber with warm amber
    internal fluid backlight + crisp ice-cyan top rim light making bone pores, pearlescent cartilage,
    and the refractive cavitation bubble sparkle with cinema-grade micro-contrast.
  - Stage C (Beat 6, X=-6.0m): Clinical dual-hand comparison stage with crisp bioluminescent rim lights
    and dark architectural studio backdrop framing the 60-year Left vs. Right X-ray integrity check.
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M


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
    """Deep moody clinical slate world ambient so warm key & surgical cyan rim lights carve sculptural contrast."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_KnuckleStudio")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.014, 0.022, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_desk_stage_a(col: bpy.types.Collection) -> None:
    """Stage A (Beat 1): Figured walnut desk, Vernier caliper, glass vial, slate backwall + MRI lightbox bokeh."""
    mat_walnut = M.make_3layer_pbr(
        "Mat_Env_DarkWalnut", (0.11, 0.062, 0.038), (0.058, 0.032, 0.019),
        rough_lo=0.28, rough_hi=0.52, coat=0.22, noise_scale=7.0, bump_scale=65.0, bump_strength=0.07,
    )
    mat_steel = M.make_3layer_pbr(
        "Mat_Env_BrushedSteel", (0.58, 0.62, 0.66), (0.38, 0.42, 0.46),
        rough_lo=0.18, rough_hi=0.36, metallic=0.92, coat=0.14, noise_scale=24.0, bump_scale=140.0, bump_strength=0.05,
    )
    mat_slate = M.make_3layer_pbr(
        "Mat_Env_SlateWall", (0.034, 0.044, 0.058), (0.020, 0.028, 0.038),
        rough_lo=0.62, rough_hi=0.86, noise_scale=5.0, bump_scale=42.0, bump_strength=0.06,
    )
    mat_brass = M.make_3layer_pbr(
        "Mat_Env_LampBrass", (0.72, 0.54, 0.24), (0.48, 0.34, 0.14),
        rough_lo=0.20, rough_hi=0.38, metallic=0.92, coat=0.16, noise_scale=18.0, bump_scale=95.0, bump_strength=0.04,
    )

    # Dark walnut workbench top + recessed steel edge frame
    bm_desk = bmesh.new()
    _add_beveled_box(bm_desk, (0.0, -0.04, C.DESK_Z - 0.024), (1.90, 0.92, 0.048), mat_idx=0, bevel_w=0.005)
    _add_beveled_box(bm_desk, (0.0, -0.04, C.DESK_Z - 0.062), (1.80, 0.84, 0.028), mat_idx=1, bevel_w=0.003)
    # Four sturdy studio steel legs
    for sx in (-0.82, 0.82):
        for sy in (-0.42, 0.34):
            _add_beveled_box(bm_desk, (sx, sy, 0.36), (0.048, 0.048, 0.72), mat_idx=1, bevel_w=0.004)
    # Grounded studio floor & architectural slate back wall + horizontal acoustic wall slats
    _add_beveled_box(bm_desk, (0.0, 0.0, -0.02), (5.5, 4.5, 0.04), mat_idx=2, bevel_w=0.0)
    _add_beveled_box(bm_desk, (0.0, 1.45, 1.45), (4.6, 0.08, 3.0), mat_idx=2, bevel_w=0.0)
    for k in range(8):
        z_slat = 0.62 + k * 0.22
        _add_beveled_box(bm_desk, (0.0, 1.39, z_slat), (3.8, 0.032, 0.065), mat_idx=2, bevel_w=0.004)
    _link_mesh("Env_BiomechDeskStudio", bm_desk, [mat_walnut, mat_steel, mat_slate], col, smooth=True)

    # Tactile desk props (Vernier caliper on left + architectural brass lamp hood overhead right -> scale & richness!)
    bm_props = bmesh.new()
    # Vernier steel caliper body + measuring jaws (grounded flush at Z=DESK_Z for crisp contact shadow!)
    _add_beveled_box(bm_props, (-0.34, -0.14, C.DESK_Z + 0.004), (0.21, 0.018, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.42, -0.16, C.DESK_Z + 0.004), (0.016, 0.062, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.36, -0.135, C.DESK_Z + 0.005), (0.042, 0.036, 0.009), mat_idx=0, bevel_w=0.0015, rot_deg=(0.0, 0.0, 22.0))
    # Brass specimen tray on right side of desk
    _add_beveled_box(bm_props, (0.36, -0.12, C.DESK_Z + 0.006), (0.14, 0.095, 0.012), mat_idx=1, bevel_w=0.003, rot_deg=(0.0, 0.0, -14.0))
    _link_mesh("Env_DeskProps", bm_props, [mat_steel, mat_brass], col, smooth=True)

    # Back-wall backlit MRI Lightbox (soft cyan-white bokeh glow behind seated character!)
    mat_mri = bpy.data.materials.new("Mat_Env_MRILightbox")
    mat_mri.use_nodes = True
    bsdf_mri = mat_mri.node_tree.nodes["Principled BSDF"]
    bsdf_mri.inputs["Base Color"].default_value = (0.26, 0.62, 0.78, 1.0)
    bsdf_mri.inputs["Emission Color"].default_value = (0.32, 0.78, 0.96, 1.0)
    bsdf_mri.inputs["Emission Strength"].default_value = 1.15
    bm_lb = bmesh.new()
    _add_beveled_box(bm_lb, (-0.52, 1.35, 1.38), (0.58, 0.036, 0.74), mat_idx=0, bevel_w=0.008)
    _add_beveled_box(bm_lb, (-0.52, 1.33, 1.38), (0.50, 0.012, 0.66), mat_idx=1, bevel_w=0.002)
    _link_mesh("Env_MRILightbox", bm_lb, [mat_steel, mat_mri], col, smooth=True)

    # V14 Warm/Cool Contrast Lighting for Stage A:
    # 1. Warm 3900K architectural overhead desk key light (carves rich skin folds & walnut sheen)
    _add_area_light("Light_StageA_WarmKey", col, (0.52, -0.58, 1.66), C.HAND_HERO_WORLD, 92.0, (1.00, 0.82, 0.64), 0.58, 0.36)
    # 2. Crisp 8200K surgical ice-cyan rim light (separates knuckles & shoulder silhouette from dark slate!)
    _add_area_light("Light_StageA_CyanRim", col, (-0.68, 0.42, 1.48), C.HAND_HERO_WORLD, 78.0, (0.52, 0.88, 1.00), 0.48, 0.72)
    # 3. Soft fill bounce from desk surface
    _add_area_light("Light_StageA_SoftFill", col, (-0.55, -0.78, 1.08), C.HAND_HERO_WORLD, 20.0, (0.84, 0.90, 1.00), 0.70, 0.45)
    # 4. V14 0.42m Softbox Eye Catchlight (never tiny POINT erased by OIDN!)
    _add_area_light(
        "Light_StageA_EyeCatchlight", col, (0.14, -0.72, 1.46), (0.00, 0.22, 1.42),
        54.0, (0.98, 0.96, 0.94), 0.42, 0.42, diffuse_fac=0.14, specular_fac=1.78,
    )


def _build_macro_stage_b(col: bpy.types.Collection) -> None:
    """Stage B (Beats 2-5): Deep obsidian-teal anatomical macro optical chamber centered at X=+6.0m."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_bg = M.make_3layer_pbr(
        "Mat_Env_MacroBackdrop", (0.010, 0.020, 0.030), (0.005, 0.011, 0.018),
        rough_lo=0.72, rough_hi=0.94, noise_scale=3.0, bump_scale=24.0, bump_strength=0.03,
    )
    bm = bmesh.new()
    # Curved concave studio cyclorama behind macro joint so edges stay silky dark with subtle rim gradient
    _add_beveled_box(bm, (ox, oy + 1.25, oz), (2.8, 0.06, 2.8), mat_idx=0, bevel_w=0.0)
    _add_beveled_box(bm, (ox, oy, oz - 0.85), (2.8, 2.4, 0.06), mat_idx=0, bevel_w=0.0)
    _link_mesh("Env_MacroChamberBackdrop", bm, [mat_bg], col, smooth=True)

    # Warm amber key illuminating golden synovial fluid + porous trabecular bone heads
    _add_area_light("Light_StageB_AmberKey", col, (ox + 0.42, oy - 0.58, oz + 0.46), (ox, oy, oz), 46.0, (1.00, 0.86, 0.68), 0.44, 0.34)
    # Crisp ice-cyan surgical rim highlighting glistening cartilage curvature & bubble meniscus
    _add_area_light("Light_StageB_CyanRim", col, (ox - 0.55, oy + 0.44, oz + 0.42), (ox, oy, oz), 64.0, (0.40, 0.90, 1.00), 0.52, 0.38)
    # Warm golden backlight through the synovial chamber (makes fluid glow like real backlit macro film!)
    _add_area_light("Light_StageB_FluidBack", col, (ox, oy + 0.55, oz - 0.05), (ox, oy, oz), 34.0, (1.00, 0.78, 0.38), 0.36, 0.24)
    # Crisp bottom specular kicker for cavitation bubble underside reflections
    _add_area_light("Light_StageB_BubbleKicker", col, (ox - 0.18, oy - 0.46, oz - 0.38), (ox, oy, oz), 18.0, (0.76, 0.96, 1.00), 0.30, 0.20, diffuse_fac=0.35, specular_fac=1.65)


def _build_dual_stage_c(col: bpy.types.Collection) -> None:
    """Stage C (Beat 6): Clean clinical obsidian comparison stage for Dr. Unger's 60-year Left vs. Right X-Ray Hands."""
    ox, oy, oz = C.DUAL_STAGE_ORIGIN
    mat_bg = M.make_3layer_pbr(
        "Mat_Env_DualBackdrop", (0.012, 0.024, 0.036), (0.006, 0.012, 0.020),
        rough_lo=0.68, rough_hi=0.90, noise_scale=4.0, bump_scale=30.0, bump_strength=0.03,
    )
    bm = bmesh.new()
    _add_beveled_box(bm, (ox, oy + 1.15, oz), (2.6, 0.06, 2.4), mat_idx=0, bevel_w=0.0)
    _add_beveled_box(bm, (ox, oy, oz - 0.65), (2.6, 2.2, 0.06), mat_idx=0, bevel_w=0.0)
    _link_mesh("Env_DualHandBackdrop", bm, [mat_bg], col, smooth=True)

    _add_area_light("Light_StageC_WarmKey", col, (ox + 0.50, oy - 0.72, oz + 0.52), (ox, oy, oz), 54.0, (0.98, 0.88, 0.76), 0.60, 0.45)
    _add_area_light("Light_StageC_EmeraldRim", col, (ox - 0.58, oy + 0.48, oz + 0.45), (ox, oy, oz), 68.0, (0.36, 0.95, 0.86), 0.65, 0.50)


def build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _ = total_frames
    _setup_world_atmosphere()
    _build_desk_stage_a(col)
    _build_macro_stage_b(col)
    _build_dual_stage_c(col)
