"""
knuckle_env.py — Architectural Biomechanics Desk Studio, Real Hand-Radiograph Lightbox
& Deep Clinical Midnight-Teal Curved Macro Cyclorama (V14 Antigravity Master Polish)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Upgrades:
  - Stage A & C (Beat 1 & Beat 6):
    * Figured walnut desk with tactile props (Vernier caliper, brass tray, amber specimen jar, brushed aluminum lamp).
    * Warm walnut architectural acoustic louvers set against deep slate panels (eliminating the flat dark void).
    * Real illuminated Medical Hand Radiograph Lightbox with sculpted skeletal hand radiograph silhouettes flush on
      frosted medical viewing glass (replaces the blank cyan rectangle!).
    * Sculpted Golden-Hour/Cyan-Rim Hollywood portrait lighting (`WarmKey 42W`, `CyanRim 46W`, `SoftFill 7.5W`,
      `EyeCatchlight 44W` at `diffuse=0.05, specular=1.85`, `Beat6_EmeraldGlow 0->16W`).
  - Stage B (Beats 2-5):
    * Deep clinical midnight-teal curved studio cyclorama + 5 out-of-focus soft luminous surgical bokeh discs
      for lush 3D studio depth (replacing the flat black box!).
    * Sculpted 33.0 W macro rig (`<= 36.0 W` budget) carving 4K photo-scanned skin pores, golden adipose lobules,
      wet ice-blue cartilage, and shimmering cavitation bubble catchlights!
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M

# Exported pure-data macro light spec so verify_framing.py can audit exposure wattage without bpy!
# Total = 33.0 W <= C.STAGE_B_LIGHT_BUDGET_W (36.0 W)
STAGE_B_LIGHTS_SPEC: tuple[tuple[str, float, tuple[float, float, float]], ...] = (
    ("Light_StageB_WarmKey", 13.0, (1.00, 0.83, 0.64)),
    ("Light_StageB_CyanRim", 11.5, (0.34, 0.88, 1.00)),
    ("Light_StageB_AmberCavity", 5.0, (1.00, 0.72, 0.28)),
    ("Light_StageB_BubbleKicker", 3.5, (0.82, 0.96, 1.00)),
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


def _add_capsule_rod(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    mat_idx: int,
    segs: int = 12,
) -> None:
    """Append a smooth rounded cylindrical bone/rod segment from `p0` to `p1`."""
    v0, v1 = Vector(p0), Vector(p1)
    ax = v1 - v0
    length = ax.length
    if length < 1e-5:
        return
    mid = 0.5 * (v0 + v1)
    rot = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=segs, radius1=radius, radius2=radius * 0.92, depth=length)
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(mid) @ rot, verts=tmp.verts)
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
    """Deep surgical slate-navy studio ambient (0.11) preserving sculptural shadows & crisp rim contrast."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_KnuckleStudio")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.010, 0.018, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.11
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_hand_radiograph_lightbox(
    col: bpy.types.Collection,
    mat_steel: bpy.types.Material,
) -> None:
    """
    Real Medical Hand Radiograph X-Ray Lightbox behind character's left shoulder (`X=-0.52, Y=1.40, Z=1.38`):
      - Brushed aluminum clinical housing + dark film border.
      - Frosted backlit cyan-slate radiograph viewing glass with subtle radial vignette.
      - Sculpted skeletal hand radiograph silhouette (carpals, 5 fanned metacarpals, 14 phalanx segments + joint rings)
        mounted flush on the illuminated glass (`Y=1.372`) so it reads unmistakably as an authentic hand X-ray film!
    """
    mat_glass = bpy.data.materials.new("Mat_Env_MRIGlass")
    mat_glass.use_nodes = True
    nt = mat_glass.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.06, 0.18, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.44, 0.58, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.62

    mat_film_dark = M.make_3layer_pbr(
        "Mat_Env_XRayFilmDark", (0.012, 0.032, 0.048), (0.006, 0.018, 0.028),
        rough_lo=0.18, rough_hi=0.34, coat=0.45, noise_scale=8.0, bump_scale=24.0, bump_strength=0.01,
    )

    mat_xray_bone = bpy.data.materials.new("Mat_Env_XRayBoneSilhouette")
    mat_xray_bone.use_nodes = True
    bsdf_xb = mat_xray_bone.node_tree.nodes["Principled BSDF"]
    bsdf_xb.inputs["Base Color"].default_value = (0.76, 0.94, 1.00, 1.0)
    bsdf_xb.inputs["Roughness"].default_value = 0.25
    bsdf_xb.inputs["Emission Color"].default_value = (0.58, 0.90, 1.00, 1.0)
    bsdf_xb.inputs["Emission Strength"].default_value = 1.45

    cx, cy, cz = -0.52, 1.40, 1.38
    bm_lb = bmesh.new()
    # Outer brushed-steel lightbox housing + top/bottom film clips
    _add_beveled_box(bm_lb, (cx, cy, cz), (0.54, 0.038, 0.70), mat_idx=0, bevel_w=0.008)
    _add_beveled_box(bm_lb, (cx, cy - 0.016, cz), (0.48, 0.010, 0.64), mat_idx=1, bevel_w=0.002)
    # Dark medical radiograph film plate mounted inside glowing border
    _add_beveled_box(bm_lb, (cx, cy - 0.023, cz), (0.41, 0.006, 0.56), mat_idx=2, bevel_w=0.0015)

    # Sculpted glowing white-cyan Hand Skeleton Radiograph sitting flush on the dark X-ray film (`Y = cy - 0.028`)!
    fy = cy - 0.028
    wrist_c = (cx, fy, cz - 0.17)
    # Distal radius/ulna wrist stubs + carpal cluster
    _add_capsule_rod(bm_lb, (cx - 0.028, fy, cz - 0.25), (cx - 0.022, fy, cz - 0.18), 0.014, mat_idx=3)
    _add_capsule_rod(bm_lb, (cx + 0.024, fy, cz - 0.25), (cx + 0.020, fy, cz - 0.18), 0.011, mat_idx=3)
    for k in range(5):
        ang = math.radians(-26.0 + k * 13.0)
        _add_capsule_rod(
            bm_lb,
            (wrist_c[0] + math.sin(ang) * 0.018, fy, wrist_c[2] - 0.008),
            (wrist_c[0] + math.sin(ang) * 0.034, fy, wrist_c[2] + 0.018),
            0.009,
            mat_idx=3,
        )

    # 5 fanned fingers (Thumb -> Pinky): metacarpal + proximal + middle + distal phalanges with visible joint gaps!
    finger_specs = [
        (-46.0, 0.068, 0.044, 0.030, 0.0, 0.0085),   # Thumb
        (-18.0, 0.096, 0.058, 0.036, 0.024, 0.0078), # Index
        (-2.0,  0.104, 0.066, 0.042, 0.026, 0.0082), # Middle
        (+13.0, 0.094, 0.058, 0.038, 0.024, 0.0076), # Ring
        (+28.0, 0.080, 0.046, 0.028, 0.020, 0.0068), # Pinky
    ]
    for deg, l_mc, l_p1, l_p2, l_p3, rad in finger_specs:
        a = math.radians(deg)
        dx_d, dz_d = math.sin(a), math.cos(a)
        base_x = wrist_c[0] + dx_d * 0.032
        base_z = wrist_c[2] + 0.022 + (0.008 if abs(deg) < 20.0 else -0.012)
        cur_d = 0.0
        for seg_i, seg_l in enumerate((l_mc, l_p1, l_p2, l_p3)):
            if seg_l <= 0.0:
                continue
            p_start = (base_x + dx_d * cur_d, fy, base_z + dz_d * cur_d)
            p_end = (base_x + dx_d * (cur_d + seg_l - 0.007), fy, base_z + dz_d * (cur_d + seg_l - 0.007))
            _add_capsule_rod(bm_lb, p_start, p_end, rad * (1.0 - 0.14 * seg_i), mat_idx=3)
            cur_d += seg_l

    # Subtle ruler calibration ticks on right edge of X-ray film
    for ti in range(7):
        tz = cz - 0.18 + ti * 0.06
        _add_beveled_box(bm_lb, (cx + 0.165, fy, tz), (0.022 if ti % 2 == 0 else 0.012, 0.003, 0.003), mat_idx=3, bevel_w=0.0)

    lb_obj = _link_mesh("Env_MRILightbox", bm_lb, [mat_steel, mat_glass, mat_film_dark, mat_xray_bone], col, smooth=True)
    lb_obj.visible_shadow = False


def _build_desk_stage_a(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    """Stage A & C (Beat 1 & Beat 6): Warm architectural walnut studio, real hand-X-ray lightbox & tactile desk props."""
    mat_walnut = M.make_3layer_pbr(
        "Mat_Env_DarkWalnut", (0.12, 0.068, 0.038), (0.058, 0.032, 0.018),
        rough_lo=0.26, rough_hi=0.48, coat=0.26, noise_scale=7.0, bump_scale=65.0, bump_strength=0.07,
    )
    mat_walnut_louver = M.make_3layer_pbr(
        "Mat_Env_WarmWalnutLouver", (0.16, 0.092, 0.048), (0.082, 0.044, 0.022),
        rough_lo=0.38, rough_hi=0.58, coat=0.14, noise_scale=6.0, bump_scale=58.0, bump_strength=0.08,
    )
    mat_steel = M.make_3layer_pbr(
        "Mat_Env_BrushedSteel", (0.58, 0.62, 0.68), (0.36, 0.40, 0.45),
        rough_lo=0.18, rough_hi=0.34, metallic=0.92, coat=0.16, noise_scale=24.0, bump_scale=140.0, bump_strength=0.05,
    )
    mat_slate = M.make_3layer_pbr(
        "Mat_Env_SlateWall", (0.028, 0.038, 0.054), (0.016, 0.024, 0.034),
        rough_lo=0.66, rough_hi=0.88, noise_scale=5.0, bump_scale=42.0, bump_strength=0.06,
    )
    mat_brass = M.make_3layer_pbr(
        "Mat_Env_LampBrass", (0.72, 0.54, 0.24), (0.48, 0.34, 0.14),
        rough_lo=0.20, rough_hi=0.36, metallic=0.92, coat=0.18, noise_scale=18.0, bump_scale=95.0, bump_strength=0.04,
    )
    mat_amber_glass = bpy.data.materials.new("Mat_Env_AmberJarGlass")
    mat_amber_glass.use_nodes = True
    bsdf_ag = mat_amber_glass.node_tree.nodes["Principled BSDF"]
    bsdf_ag.inputs["Base Color"].default_value = (0.52, 0.24, 0.06, 1.0)
    bsdf_ag.inputs["Roughness"].default_value = 0.08
    bsdf_ag.inputs["IOR"].default_value = 1.52
    if "Transmission Weight" in bsdf_ag.inputs:
        bsdf_ag.inputs["Transmission Weight"].default_value = 0.85
    if "Coat Weight" in bsdf_ag.inputs:
        bsdf_ag.inputs["Coat Weight"].default_value = 0.45

    bm_desk = bmesh.new()
    # Figured walnut workbench in front of seated actor (`Y = -0.34..+0.08`, leaving room for knees/torso at Y=0.34!)
    _add_beveled_box(bm_desk, (0.0, -0.18, C.DESK_Z - 0.024), (1.96, 0.68, 0.048), mat_idx=0, bevel_w=0.005)
    _add_beveled_box(bm_desk, (0.0, -0.18, C.DESK_Z - 0.062), (1.84, 0.58, 0.028), mat_idx=1, bevel_w=0.003)
    for sx in (-0.84, 0.84):
        for sy in (-0.44, 0.06):
            _add_beveled_box(bm_desk, (sx, sy, 0.36), (0.048, 0.048, 0.72), mat_idx=1, bevel_w=0.004)
    # Studio floor & architectural slate back wall
    _add_beveled_box(bm_desk, (0.0, 0.0, -0.02), (5.5, 4.5, 0.04), mat_idx=2, bevel_w=0.0)
    _add_beveled_box(bm_desk, (0.0, 1.50, 1.45), (4.8, 0.08, 3.0), mat_idx=2, bevel_w=0.0)
    # Warm vertical walnut architectural acoustic louvers on the right half (`X = +0.08..+1.55`) -> lush warm bokeh!
    for k in range(15):
        lx = 0.10 + k * 0.105
        _add_beveled_box(bm_desk, (lx, 1.43, 1.45), (0.042, 0.055, 2.70), mat_idx=3, bevel_w=0.004)
    # Subtle horizontal architectural shelf rail behind left shoulder below X-ray lightbox
    _add_beveled_box(bm_desk, (-0.52, 1.41, 0.96), (0.76, 0.09, 0.032), mat_idx=3, bevel_w=0.004)
    _link_mesh("Env_BiomechDeskStudio", bm_desk, [mat_walnut, mat_steel, mat_slate, mat_walnut_louver], col, smooth=True)

    # Tactile desk props (Vernier caliper, brass specimen tray, amber apothecary jar & brushed-aluminum desk lamp!)
    bm_props = bmesh.new()
    # Vernier steel caliper resting flush on desk left
    _add_beveled_box(bm_props, (-0.34, -0.22, C.DESK_Z + 0.004), (0.21, 0.018, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.42, -0.24, C.DESK_Z + 0.004), (0.016, 0.062, 0.006), mat_idx=0, bevel_w=0.0012, rot_deg=(0.0, 0.0, 22.0))
    _add_beveled_box(bm_props, (-0.36, -0.215, C.DESK_Z + 0.005), (0.042, 0.036, 0.009), mat_idx=0, bevel_w=0.0015, rot_deg=(0.0, 0.0, 22.0))
    # Brass specimen tray on desk right
    _add_beveled_box(bm_props, (0.36, -0.20, C.DESK_Z + 0.006), (0.14, 0.095, 0.012), mat_idx=1, bevel_w=0.003, rot_deg=(0.0, 0.0, -14.0))
    # Amber glass anatomical specimen jar with brass lid (`(0.47, -0.06, C.DESK_Z)`)
    prev_n = len(bm_props.faces)
    bmesh.ops.create_cone(
        bm_props, cap_ends=True, segments=28, radius1=0.036, radius2=0.035, depth=0.115,
        matrix=Matrix.Translation((0.47, -0.06, C.DESK_Z + 0.058)),
    )
    for f in list(bm_props.faces)[prev_n:]:
        f.material_index = 2
    prev_n2 = len(bm_props.faces)
    bmesh.ops.create_cone(
        bm_props, cap_ends=True, segments=28, radius1=0.031, radius2=0.031, depth=0.022,
        matrix=Matrix.Translation((0.47, -0.06, C.DESK_Z + 0.125)),
    )
    for f in list(bm_props.faces)[prev_n2:]:
        f.material_index = 1
    # Brushed-aluminum architectural desk lamp silhouette (`(-0.56, -0.02, C.DESK_Z)`)
    prev_n3 = len(bm_props.faces)
    bmesh.ops.create_cone(
        bm_props, cap_ends=True, segments=28, radius1=0.068, radius2=0.058, depth=0.018,
        matrix=Matrix.Translation((-0.56, -0.02, C.DESK_Z + 0.009)),
    )
    for f in list(bm_props.faces)[prev_n3:]:
        f.material_index = 0
    _add_capsule_rod(bm_props, (-0.56, -0.02, C.DESK_Z + 0.016), (-0.62, 0.04, C.DESK_Z + 0.28), 0.009, mat_idx=0)
    _add_capsule_rod(bm_props, (-0.62, 0.04, C.DESK_Z + 0.28), (-0.42, -0.02, C.DESK_Z + 0.44), 0.008, mat_idx=0)
    prev_n4 = len(bm_props.faces)
    bmesh.ops.create_cone(
        bm_props, cap_ends=True, segments=24, radius1=0.056, radius2=0.026, depth=0.095,
        matrix=Matrix.Translation((-0.39, -0.04, C.DESK_Z + 0.41)) @ Euler((math.radians(24.0), math.radians(38.0), 0.0), "XYZ").to_matrix().to_4x4(),
    )
    for f in list(bm_props.faces)[prev_n4:]:
        f.material_index = 1
    _link_mesh("Env_DeskProps", bm_props, [mat_steel, mat_brass, mat_amber_glass], col, smooth=True)

    # Real Hand-Radiograph X-Ray Lightbox (NOT a blank cyan rectangle!)
    _build_hand_radiograph_lightbox(col, mat_steel)

    # V14 Sculpted Golden-Hour / Cyan-Rim Hollywood Portrait Lighting:
    # 1. Warm 4000K 3/4 Rembrandt key carving cheekbones, nose bridge, knuckles & navy sweater knit
    _add_area_light("Light_StageA_WarmKey", col, (0.94, -0.58, 1.74), (0.00, 0.10, 1.12), 42.0, (1.00, 0.83, 0.64), 0.62, 0.46)
    # 2. Crisp 8400K surgical cyan rim light separating real feathered hair & shoulders cleanly off studio wall
    _add_area_light("Light_StageA_CyanRim", col, (-0.86, 0.72, 1.64), (0.00, 0.14, 1.14), 46.0, (0.38, 0.88, 1.00), 0.50, 0.76)
    # 3. Soft architectural studio fill keeping shadows clean without losing cheekbone sculpting
    _add_area_light("Light_StageA_SoftFill", col, (-0.82, -0.84, 1.18), (0.00, 0.08, 1.08), 7.5, (0.82, 0.90, 1.00), 0.76, 0.52)
    # 4. V14 0.42m Softbox Eye Catchlight (near-zero diffuse so it ONLY puts crisp life glints in eyes!)
    _add_area_light(
        "Light_StageA_EyeCatchlight", col, (0.18, -0.82, 1.38), C.ACTOR_EYES_WORLD,
        44.0, (0.98, 0.96, 0.94), 0.42, 0.42, diffuse_fac=0.05, specular_fac=1.85,
    )
    # 5. Beat 6 Clinical-Emerald Hero Uplift (0W during Beat 1 -> 16W subtle emerald glow on raised X-ray hands!)
    em_lobj = _add_area_light(
        "Light_Beat6_EmeraldGlow", col, (0.00, -0.58, 0.86), C.DUAL_STAGE_ORIGIN,
        0.0, (0.18, 0.96, 0.68), 0.64, 0.30, diffuse_fac=0.45, specular_fac=1.35,
    )
    for f, ew in ((1, 0.0), (1539, 0.0), (1552, 16.0), (total_frames, 16.0)):
        em_lobj.data.energy = ew
        em_lobj.data.keyframe_insert("energy", frame=f)


def _build_macro_stage_b(col: bpy.types.Collection) -> None:
    """
    Stage B (Beats 2-5): Deep clinical midnight-teal curved studio cyclorama + soft out-of-focus bokeh discs
    with sculpted 33.0 W directional macro exposure (`<= 36.0 W` budget — lush clinical depth, ZERO black void!).
    """
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_cyc = M.make_3layer_pbr(
        "Mat_Env_ClinicalTealCyclorama", (0.010, 0.026, 0.040), (0.005, 0.014, 0.024),
        rough_lo=0.72, rough_hi=0.92, noise_scale=2.6, bump_scale=20.0, bump_strength=0.015,
    )

    # Seamless curved studio cyclorama sweeping from floor (`oz - 0.95`) smoothly up behind `+Y` (`oy + 1.48`)
    bm = bmesh.new()
    nx, nv = 24, 18
    x_span = 3.8
    grid: list[list[bmesh.types.BMVert]] = []
    for xi in range(nx + 1):
        u_x = (xi / float(nx)) - 0.5
        x_val = ox + u_x * x_span
        # Slight horizontal bowl curve so side sweeps (`±19°`) never see a harsh backdrop corner!
        bowl_y = -0.24 * (u_x * 2.0) ** 2
        col_vs: list[bmesh.types.BMVert] = []
        for vi in range(nv + 1):
            t = vi / float(nv)
            if t < 0.30:
                # Floor approaching curve
                s = t / 0.30
                y_val = C.lerp(oy - 1.10, oy + 0.65, s) + bowl_y
                z_val = oz - 0.96
            elif t < 0.65:
                # Smooth quarter-circle studio sweep radius = 0.83m
                ang = C.lerp(0.0, 0.5 * math.pi, (t - 0.30) / 0.35)
                y_val = oy + 0.65 + 0.83 * math.sin(ang) + bowl_y
                z_val = oz - 0.96 + 0.83 * (1.0 - math.cos(ang))
            else:
                # Tall vertical back wall
                s = (t - 0.65) / 0.35
                y_val = oy + 1.48 + bowl_y
                z_val = C.lerp(oz - 0.13, oz + 1.85, s)
            col_vs.append(bm.verts.new((x_val, y_val, z_val)))
        grid.append(col_vs)
    for xi in range(nx):
        for vi in range(nv):
            f = bm.faces.new((grid[xi][vi], grid[xi + 1][vi], grid[xi + 1][vi + 1], grid[xi][vi + 1]))
            f.material_index = 0
    _link_mesh("Env_MacroChamberBackdrop", bm, [mat_cyc], col, smooth=True)

    # 5 subtle out-of-focus soft luminous surgical bokeh discs far behind (`Y = oy + 1.28..1.38`, zero shadow casting)
    bokeh_specs = [
        ("Env_StageB_Bokeh_0", (ox - 0.62, oy + 1.32, oz + 0.44), 0.11, (0.14, 0.66, 0.84), 0.42),
        ("Env_StageB_Bokeh_1", (ox + 0.58, oy + 1.35, oz + 0.36), 0.14, (0.12, 0.58, 0.78), 0.38),
        ("Env_StageB_Bokeh_2", (ox - 0.44, oy + 1.30, oz - 0.34), 0.09, (0.90, 0.68, 0.30), 0.34),
        ("Env_StageB_Bokeh_3", (ox + 0.48, oy + 1.36, oz - 0.28), 0.12, (0.16, 0.70, 0.88), 0.36),
        ("Env_StageB_Bokeh_4", (ox + 0.04, oy + 1.38, oz + 0.56), 0.15, (0.18, 0.64, 0.82), 0.32),
    ]
    for b_name, b_loc, b_rad, b_rgb, b_str in bokeh_specs:
        mat_bk = bpy.data.materials.new(f"Mat_{b_name}")
        mat_bk.use_nodes = True
        nt_b = mat_bk.node_tree
        nt_b.nodes.clear()
        out_b = nt_b.nodes.new("ShaderNodeOutputMaterial")
        lw_b = nt_b.nodes.new("ShaderNodeLayerWeight")
        lw_b.inputs["Blend"].default_value = 0.52
        pow_b = nt_b.nodes.new("ShaderNodeMath")
        pow_b.operation = "POWER"
        nt_b.links.new(lw_b.outputs["Facing"], pow_b.inputs[0])
        pow_b.inputs[1].default_value = 1.8
        inv_b = nt_b.nodes.new("ShaderNodeMath")
        inv_b.operation = "SUBTRACT"
        inv_b.inputs[0].default_value = 1.0
        nt_b.links.new(pow_b.outputs["Value"], inv_b.inputs[1])
        mul_b = nt_b.nodes.new("ShaderNodeMath")
        mul_b.operation = "MULTIPLY"
        nt_b.links.new(inv_b.outputs["Value"], mul_b.inputs[0])
        mul_b.inputs[1].default_value = b_str
        em_b = nt_b.nodes.new("ShaderNodeEmission")
        em_b.inputs["Color"].default_value = (*b_rgb, 1.0)
        nt_b.links.new(mul_b.outputs["Value"], em_b.inputs["Strength"])
        tr_b = nt_b.nodes.new("ShaderNodeBsdfTransparent")
        add_b = nt_b.nodes.new("ShaderNodeAddShader")
        nt_b.links.new(tr_b.outputs["BSDF"], add_b.inputs[0])
        nt_b.links.new(em_b.outputs["Emission"], add_b.inputs[1])
        nt_b.links.new(add_b.outputs["Shader"], out_b.inputs["Surface"])

        bm_bk = bmesh.new()
        bmesh.ops.create_circle(bm_bk, cap_ends=True, segments=28, radius=b_rad)
        bmesh.ops.transform(
            bm_bk,
            matrix=Matrix.Translation(b_loc) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            verts=bm_bk.verts,
        )
        bk_obj = _link_mesh(b_name, bm_bk, [mat_bk], col, smooth=True)
        bk_obj.visible_shadow = False

    # Sculpted directional macro lighting rig (`33.0 W` total <= `36.0 W` budget — crisp 4K skin pores & golden fluid!)
    # 1. Warm high-side key carving 4K photo-scanned skin pores, dorsal hairs, fingernail & adipose fat lobules
    _add_area_light("Light_StageB_WarmKey", col, (ox + 0.56, oy - 0.72, oz + 0.58), (ox, oy, oz), 13.0, (1.00, 0.83, 0.64), 0.40, 0.30)
    # 2. Cool surgical cyan rim separating full finger silhouette, adjacent fingers & wet cartilage from clinical teal
    _add_area_light("Light_StageB_CyanRim", col, (ox - 0.62, oy + 0.45, oz + 0.55), (ox, oy, oz), 11.5, (0.34, 0.88, 1.00), 0.46, 0.32)
    # 3. Warm honey-amber backlight illuminating golden synovial fluid meniscus & subcutaneous fat glow
    _add_area_light("Light_StageB_AmberCavity", col, (ox, oy + 0.52, oz - 0.14), (ox, oy, oz), 5.0, (1.00, 0.72, 0.28), 0.32, 0.22, diffuse_fac=0.55, specular_fac=1.40)
    # 4. Crisp specular-only lower kicker for razor-sharp cavitation bubble catchlights (`diffuse_fac=0.12`)
    _add_area_light("Light_StageB_BubbleKicker", col, (ox - 0.22, oy - 0.65, oz - 0.32), (ox, oy, oz), 3.5, (0.82, 0.96, 1.00), 0.26, 0.18, diffuse_fac=0.12, specular_fac=1.80)


def build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _setup_world_atmosphere()
    _build_desk_stage_a(col, total_frames=total_frames)
    _build_macro_stage_b(col)
