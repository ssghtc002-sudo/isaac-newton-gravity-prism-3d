"""
painkiller_env.py — 3 Bespoke Cinematic Environments & Sculpted Exposure Lighting (V14 Master)
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Stages:
  1. Stage A (X = 0.0 m, Beats 1 & 6 — Warm Evening Living Room / Kitchen Counter):
     - Figured warm oak tabletop (`Z=0.76`), embossed aluminum-foil blister pack with 1 popped open cavity,
       frosted ceramic evening lamp casting cozy `3900K` golden-amber pools, dark twilight-teal architectural
       window louvers (`8200K` rim contrast), and out-of-focus foliage silhouette depth.
  2. Stage B (X = +6.0 m, Beat 2 — Pulsing Arterial Bloodstream Highway):
     - Curved organic ruby-crimson arterial chamber with wet longitudinal endothelial ridges, soft cellular
       depth bokeh, and sculpted directional macro rig (`STAGE_B_LIGHTS_SPEC`, `38.0 W <= 42.0 W`).
  3. Stage C (X = +12.0 m, Beats 3–5 — Molecular COX-2 & Nociceptor Nerve Arena):
     - Deep velvety indigo-crimson organic biological cyclorama + sculpted cell-membrane floor + soft
       bioluminescent depth bokeh discs + sculpted macro rig (`STAGE_C_LIGHTS_SPEC`, `36.0 W <= 40.0 W`).
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import painkiller_contract as C
import painkiller_materials as M

# Exported pure-data light specs audited by verify_framing.py without bpy!
STAGE_B_LIGHTS_SPEC: tuple[tuple[str, float, tuple[float, float, float]], ...] = (
    ("Light_StageB_GoldKey", 14.5, (1.00, 0.80, 0.42)),
    ("Light_StageB_RubyRim", 12.5, (1.00, 0.28, 0.34)),
    ("Light_StageB_PlasmaBack", 7.0, (0.98, 0.44, 0.24)),
    ("Light_StageB_SpecKicker", 4.0, (0.85, 0.94, 1.00)),
)

STAGE_C_LIGHTS_SPEC: tuple[tuple[str, float, tuple[float, float, float]], ...] = (
    ("Light_StageC_WarmGoldKey", 13.5, (1.00, 0.82, 0.56)),
    ("Light_StageC_SapphireRim", 12.0, (0.28, 0.82, 1.00)),
    ("Light_StageC_CrimsonUnder", 6.5, (1.00, 0.24, 0.16)),
    ("Light_StageC_KeyCatchlight", 4.0, (1.00, 0.92, 0.72)),
)


def _link_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    smooth: bool = True,
) -> bpy.types.Object:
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
    """Deep twilight-amber evening ambient (0.11) keeping living-room shadows warm & internal stages sculptural."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_PainkillerCinema")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.012, 0.016, 0.026, 1.0)
    bg.inputs["Strength"].default_value = 0.11
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_blister_pack(col: bpy.types.Collection, mat_foil: bpy.types.Material, mat_pvc: bpy.types.Material, mat_red: bpy.types.Material, mat_ivory: bpy.types.Material) -> None:
    """Anti-Toy Embossed Aluminum Blister Pack resting flush on Z=DESK_Z with 5 intact pills + 1 popped open cavity!"""
    cx, cy, cz = -0.22, -0.17, C.DESK_Z
    rot_m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.radians(-18.0), 4, "Z")

    bm = bmesh.new()
    # Embossed metallic foil card (`0.095 x 0.062 x 0.002 m`)
    _add_beveled_box(bm, (0.0, 0.0, 0.0012), (0.096, 0.064, 0.0022), mat_idx=0, bevel_w=0.0008)

    # 2x3 grid of blister cavities (slot 0 popped open with curled foil flaps, slots 1..5 holding crimson-ivory pills!)
    slot_idx = 0
    for row in (-0.016, +0.016):
        for col_x in (-0.030, 0.000, +0.030):
            if slot_idx == 0:
                # Torn open aluminum foil flaps around popped front-left pocket!
                for ang_f in (0.0, 120.0, 240.0):
                    rad_a = math.radians(ang_f)
                    fx = col_x + 0.007 * math.cos(rad_a)
                    fy = row + 0.005 * math.sin(rad_a)
                    _add_beveled_box(bm, (fx, fy, 0.0038), (0.006, 0.004, 0.0006), mat_idx=0, bevel_w=0.0, rot_deg=(38.0, -25.0, ang_f))
            else:
                # Translucent thermoformed PVC dome
                prev_n = len(bm.faces)
                bmesh.ops.create_uvsphere(
                    bm, u_segments=16, v_segments=10, radius=1.0,
                    matrix=Matrix.Translation((col_x, row, 0.0022)) @ Matrix.Diagonal((0.0115, 0.0068, 0.0062, 1.0)),
                )
                for f in list(bm.faces)[prev_n:]:
                    f.material_index = 1
                # Two-tone pill nestled cleanly inside the translucent blister dome
                for side_sgn, m_i in ((-1.0, 2), (+1.0, 3)):
                    prev_p = len(bm.faces)
                    bmesh.ops.create_uvsphere(
                        bm, u_segments=12, v_segments=8, radius=1.0,
                        matrix=Matrix.Translation((col_x + side_sgn * 0.0035, row, 0.0036)) @ Matrix.Diagonal((0.0052, 0.0036, 0.0034, 1.0)),
                    )
                    for f in list(bm.faces)[prev_p:]:
                        f.material_index = m_i
            slot_idx += 1

    bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
    _link_mesh("Env_Hero_BlisterPack", bm, [mat_foil, mat_pvc, mat_red, mat_ivory], col, smooth=True)


def _build_living_room_stage_a(col: bpy.types.Collection, total_frames: int) -> None:
    """Stage A (Beats 1 & 6): Warm golden-amber evening living room, oak table, blister pack, lamp & twilight louvers."""
    mat_oak = M.make_3layer_pbr(
        "Mat_Env_WarmOakTable", (0.24, 0.145, 0.075), (0.14, 0.080, 0.038),
        rough_lo=0.28, rough_hi=0.48, coat=0.24, noise_scale=6.5, bump_scale=72.0, bump_strength=0.07,
    )
    mat_wall = M.make_3layer_pbr(
        "Mat_Env_EveningPlaster", (0.042, 0.056, 0.074), (0.024, 0.034, 0.048),
        rough_lo=0.72, rough_hi=0.92, noise_scale=4.0, bump_scale=38.0, bump_strength=0.05,
    )
    mat_louver = M.make_3layer_pbr(
        "Mat_Env_TwilightTealLouver", (0.025, 0.068, 0.088), (0.014, 0.042, 0.058),
        rough_lo=0.42, rough_hi=0.64, coat=0.12, noise_scale=8.0, bump_scale=60.0, bump_strength=0.05,
    )
    mat_brass = M.make_3layer_pbr(
        "Mat_Env_WarmBrass", (0.76, 0.56, 0.22), (0.50, 0.35, 0.12),
        rough_lo=0.18, rough_hi=0.34, metallic=0.94, coat=0.18, noise_scale=20.0, bump_scale=110.0, bump_strength=0.04,
    )
    mat_ceramic = M.make_3layer_pbr(
        "Mat_Env_LampCeramic", (0.82, 0.74, 0.62), (0.68, 0.58, 0.46),
        rough_lo=0.34, rough_hi=0.52, coat=0.20, noise_scale=10.0, bump_scale=65.0, bump_strength=0.04,
    )
    mat_shade = bpy.data.materials.new("Mat_Env_AmberLampShade")
    mat_shade.use_nodes = True
    bsdf_sh = mat_shade.node_tree.nodes["Principled BSDF"]
    bsdf_sh.inputs["Base Color"].default_value = (1.00, 0.76, 0.42, 1.0)
    bsdf_sh.inputs["Roughness"].default_value = 0.68
    bsdf_sh.inputs["Emission Color"].default_value = (1.00, 0.66, 0.28, 1.0)
    bsdf_sh.inputs["Emission Strength"].default_value = 1.65

    mat_foil = M.make_3layer_pbr(
        "Mat_Env_BlisterFoil", (0.78, 0.81, 0.85), (0.56, 0.60, 0.64),
        rough_lo=0.14, rough_hi=0.30, metallic=0.95, coat=0.15, noise_scale=42.0, bump_scale=220.0, bump_strength=0.12,
    )
    mat_pvc = M.make_borosilicate_glass_mat("Mat_Env_BlisterPVC", tint_rgb=(0.94, 0.96, 0.98), roughness=0.08, ior=1.48, transmission=0.88)
    mat_pill_r = M.make_gel_capsule_mat("Mat_Env_BlisterPillRed", (0.76, 0.045, 0.055), (0.52, 0.024, 0.032))
    mat_pill_w = M.make_gel_capsule_mat("Mat_Env_BlisterPillIvory", (0.94, 0.91, 0.84), (0.82, 0.78, 0.70))

    mat_foliage = M.make_3layer_pbr(
        "Mat_Env_PlantFoliage", (0.045, 0.145, 0.062), (0.022, 0.085, 0.035),
        rough_lo=0.34, rough_hi=0.54, subsurface=0.22, noise_scale=12.0, bump_scale=80.0, bump_strength=0.06,
    )

    bm_room = bmesh.new()
    # Warm figured oak dining/kitchen tabletop (`Y = -0.48..+0.08`, leaving room for actor knees at Y=0.34!)
    _add_beveled_box(bm_room, (0.0, -0.18, C.DESK_Z - 0.024), (1.98, 0.68, 0.048), mat_idx=0, bevel_w=0.006)
    _add_beveled_box(bm_room, (0.0, -0.18, C.DESK_Z - 0.062), (1.84, 0.56, 0.026), mat_idx=3, bevel_w=0.003)
    for sx in (-0.82, 0.82):
        for sy in (-0.42, 0.05):
            _add_beveled_box(bm_room, (sx, sy, 0.36), (0.048, 0.048, 0.72), mat_idx=0, bevel_w=0.004)
    # Floor & evening plaster back wall
    _add_beveled_box(bm_room, (0.0, 0.0, -0.02), (5.8, 4.8, 0.04), mat_idx=1, bevel_w=0.0)
    _add_beveled_box(bm_room, (0.0, 1.54, 1.45), (5.2, 0.08, 3.1), mat_idx=1, bevel_w=0.0)
    # Dark twilight-teal architectural window louvers on left background (`X = -1.35..-0.18`)
    for k in range(11):
        z_l = 0.64 + k * 0.145
        _add_beveled_box(bm_room, (-0.72, 1.45, z_l), (1.18, 0.042, 0.055), mat_idx=2, bevel_w=0.004, rot_deg=(18.0, 0.0, 0.0))
    # Warm oak credenza shelf behind character's right shoulder (`X = +0.58, Y = 1.28, Z = 0.88`)
    _add_beveled_box(bm_room, (0.58, 1.28, 0.86), (0.92, 0.38, 0.042), mat_idx=0, bevel_w=0.005)
    _link_mesh("Env_LivingRoomArchitecture", bm_room, [mat_oak, mat_wall, mat_louver, mat_brass], col, smooth=True)

    # Cozy Glowing Warm Amber Ceramic Table Lamp on background credenza (`X = +0.46, Y = 1.26, Z = 0.88`) -> golden bokeh!
    bm_lamp = bmesh.new()
    prev_n = len(bm_lamp.faces)
    bmesh.ops.create_uvsphere(
        bm_lamp, u_segments=24, v_segments=16, radius=1.0,
        matrix=Matrix.Translation((0.46, 1.26, 1.02)) @ Matrix.Diagonal((0.10, 0.10, 0.14, 1.0)),
    )
    for f in list(bm_lamp.faces)[prev_n:]:
        f.material_index = 0
    prev_n2 = len(bm_lamp.faces)
    bmesh.ops.create_cone(
        bm_lamp, cap_ends=False, segments=28, radius1=0.165, radius2=0.115, depth=0.22,
        matrix=Matrix.Translation((0.46, 1.26, 1.25)),
    )
    for f in list(bm_lamp.faces)[prev_n2:]:
        f.material_index = 1
    _link_mesh("Env_WarmAmberLamp", bm_lamp, [mat_ceramic, mat_shade], col, smooth=True)

    # Subtle out-of-focus potted indoor foliage silhouette behind left shoulder (`X = -0.56, Y = 1.18`)
    bm_plant = bmesh.new()
    bmesh.ops.create_cone(
        bm_plant, cap_ends=True, segments=20, radius1=0.08, radius2=0.105, depth=0.18,
        matrix=Matrix.Translation((-0.58, 1.18, 0.96)),
    )
    for f in bm_plant.faces:
        f.material_index = 0
    for li in range(7):
        ang = math.radians(-50.0 + li * 34.0)
        prev_l = len(bm_plant.faces)
        bmesh.ops.create_uvsphere(
            bm_plant, u_segments=10, v_segments=8, radius=1.0,
            matrix=Matrix.Translation((-0.58 + 0.12 * math.cos(ang), 1.18 + 0.08 * math.sin(ang), 1.16 + 0.04 * (li % 3)))
            @ Euler((math.radians(28.0), math.radians(-18.0), ang), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((0.11, 0.055, 0.008, 1.0)),
        )
        for f in list(bm_plant.faces)[prev_l:]:
            f.material_index = 1
    _link_mesh("Env_BackgroundFoliage", bm_plant, [mat_ceramic, mat_foliage], col, smooth=True)

    # Hero foreground blister pack resting flush on warm oak table
    _build_blister_pack(col, mat_foil, mat_pvc, mat_pill_r, mat_pill_w)

    # Hollywood Golden-Hour / Cool Twilight-Rim Portrait Lighting:
    # 1. Warm 3900K 3/4 golden-amber key sculpting cheekbones, capsule gloss & forest-olive knit
    _add_area_light("Light_StageA_AmberKey", col, (0.94, -0.58, 1.72), (0.00, 0.12, 1.15), 42.0, (1.00, 0.80, 0.56), 0.64, 0.48)
    # 2. Cool 8200K evening twilight window rim separating real feathered hair & shoulders cleanly
    _add_area_light("Light_StageA_TwilightRim", col, (-0.88, 0.72, 1.66), (0.00, 0.14, 1.18), 46.0, (0.36, 0.82, 1.00), 0.52, 0.78)
    # 3. Soft evening fill preserving rich sculptural shadow depth
    _add_area_light("Light_StageA_SoftFill", col, (-0.84, -0.82, 1.18), (0.00, 0.08, 1.12), 7.5, (0.86, 0.90, 1.00), 0.76, 0.52)
    # 4. V14 0.42m Softbox Eye Catchlight (near-zero diffuse so it ONLY paints crisp cinema glints in eyes!)
    _add_area_light(
        "Light_StageA_EyeCatchlight", col, (0.18, -0.82, 1.38), C.ACTOR_EYES_WORLD,
        44.0, (1.00, 0.96, 0.90), 0.42, 0.42, diffuse_fac=0.05, specular_fac=1.85,
    )
    # 5. Beat 6 Warm Golden Relief Uplift (`0 W` during Beat 1 -> `16 W` soft golden aura on relieved smile!)
    gold_lobj = _add_area_light(
        "Light_Beat6_GoldenRelief", col, (0.00, -0.62, 0.94), C.ACTOR_CHEST_WORLD,
        0.0, (1.00, 0.76, 0.30), 0.64, 0.34, diffuse_fac=0.45, specular_fac=1.35,
    )
    for f, ew in ((1, 0.0), (1536, 0.0), (1565, 16.0), (1730, 12.0), (total_frames, 8.0)):
        gold_lobj.data.energy = ew
        gold_lobj.data.keyframe_insert("energy", frame=f)


def _build_bloodstream_stage_b(col: bpy.types.Collection, total_frames: int) -> None:
    """
    Stage B (Beat 2, X = +6.0 m): Sweeping organic pulsing arterial vessel tunnel along +X
    with sculpted endothelial ridges & 38.0 W directional cinema lighting (`<= 42.0 W` budget)!
    """
    ox, oy, oz = C.ARTERY_STAGE_ORIGIN
    mat_art = M.make_crimson_artery_mat("Mat_StageB_ArteryWall")

    # Sweeping curved translucent organic arterial tube (open ends for endless tunnel depth!)
    bm = bmesh.new()
    segs_u = 44
    segs_v = 28
    half_len = 0.5 * C.ARTERY_LENGTH
    rings: list[list[bmesh.types.BMVert]] = []
    for ui in range(segs_u + 1):
        u = ui / float(segs_u)
        x_val = ox - half_len + u * C.ARTERY_LENGTH
        # Gentle organic S-bend curving smoothly so tunnel feels alive and deep!
        cy = oy + 0.14 * math.sin(u * math.pi * 1.65)
        cz = oz + 0.08 * math.cos(u * math.pi * 1.45)
        row: list[bmesh.types.BMVert] = []
        for vi in range(segs_v):
            ang = (math.tau * vi) / segs_v
            # Organic longitudinal endothelial tissue ripples
            r_loc = C.ARTERY_RADIUS * (1.0 + 0.048 * math.sin(6.0 * ang + u * 5.0) + 0.025 * math.cos(11.0 * ang - u * 8.0))
            row.append(bm.verts.new((x_val, cy + r_loc * math.cos(ang), cz + r_loc * math.sin(ang))))
        rings.append(row)

    for ui in range(segs_u):
        a, b = rings[ui], rings[ui + 1]
        for vi in range(segs_v):
            v2 = (vi + 1) % segs_v
            # Flip winding inward so normals face inside the artery toward the camera!
            f = bm.faces.new((a[vi], a[v2], b[v2], b[vi]))
            f.material_index = 0

    art_obj = _link_mesh("Env_StageB_ArteryTunnel", bm, [mat_art], col, smooth=True)
    # Keyframe subtle 72 BPM systolic pulse expansion across Beat 2 (`f=277..588`)
    for f in sorted(set(range(277, 589, 4)) | {277, 588}):
        p = C.artery_pulse_at(float(f))
        sc_r = 1.0 + 0.032 * p
        art_obj.scale = Vector((1.0, sc_r, sc_r))
        art_obj.keyframe_insert("scale", frame=f)

    # Sculpted 38.0 W directional arterial lighting (carves concave RBC dimples & sparkling gold keys!)
    _add_area_light("Light_StageB_GoldKey", col, (ox - 0.45, oy - 0.14, oz + 0.20), (ox + 0.40, oy, oz), 14.5, (1.00, 0.80, 0.42), 0.36, 0.24)
    _add_area_light("Light_StageB_RubyRim", col, (ox + 0.85, oy + 0.16, oz + 0.18), (ox - 0.20, oy, oz), 12.5, (1.00, 0.28, 0.34), 0.40, 0.28)
    _add_area_light("Light_StageB_PlasmaBack", col, (ox + 1.35, oy, oz), (ox, oy, oz), 7.0, (0.98, 0.44, 0.24), 0.42, 0.42, diffuse_fac=0.65, specular_fac=1.40)
    _add_area_light("Light_StageB_SpecKicker", col, (ox - 0.10, oy - 0.18, oz - 0.18), (ox + 0.25, oy, oz), 4.0, (0.85, 0.94, 1.00), 0.28, 0.18, diffuse_fac=0.14, specular_fac=1.80)


def _build_molecular_stage_c(col: bpy.types.Collection) -> None:
    """
    Stage C (Beats 3–5, X = +12.0 m): Deep velvety indigo-crimson organic biological cyclorama +
    undulating cell-membrane tissue floor + soft luminous depth bokeh discs (`36.0 W <= 40.0 W` budget)!
    """
    ox, oy, oz = C.MOLECULAR_STAGE_ORIGIN
    mat_cyc = M.make_3layer_pbr(
        "Mat_StageC_BioCyclorama", (0.018, 0.014, 0.036), (0.008, 0.007, 0.018),
        rough_lo=0.74, rough_hi=0.94, noise_scale=2.5, bump_scale=22.0, bump_strength=0.02,
    )
    mat_mem = M.make_3layer_pbr(
        "Mat_StageC_CellMembrane", (0.14, 0.038, 0.068), (0.065, 0.020, 0.044),
        rough_lo=0.26, rough_hi=0.46, coat=0.45, subsurface=0.24, noise_scale=7.5, bump_scale=52.0, bump_strength=0.14,
    )

    # Curved velvety deep biological cyclorama wrapping smoothly behind `+Y`
    bm_c = bmesh.new()
    nx, nv = 22, 16
    grid: list[list[bmesh.types.BMVert]] = []
    for xi in range(nx + 1):
        ux = (xi / float(nx)) - 0.5
        xv = ox + ux * 4.2
        bowl_y = -0.28 * (ux * 2.0) ** 2
        col_vs: list[bmesh.types.BMVert] = []
        for vi in range(nv + 1):
            t = vi / float(nv)
            if t < 0.30:
                s = t / 0.30
                yv = C.lerp(oy - 1.15, oy + 0.72, s) + bowl_y
                zv = oz - 0.85
            elif t < 0.65:
                ang = C.lerp(0.0, 0.5 * math.pi, (t - 0.30) / 0.35)
                yv = oy + 0.72 + 0.85 * math.sin(ang) + bowl_y
                zv = oz - 0.85 + 0.85 * (1.0 - math.cos(ang))
            else:
                s = (t - 0.65) / 0.35
                yv = oy + 1.57 + bowl_y
                zv = C.lerp(oz, oz + 1.95, s)
            col_vs.append(bm_c.verts.new((xv, yv, zv)))
        grid.append(col_vs)
    for xi in range(nx):
        for vi in range(nv):
            bm_c.faces.new((grid[xi][vi], grid[xi + 1][vi], grid[xi + 1][vi + 1], grid[xi][vi + 1])).material_index = 0
    _link_mesh("Env_StageC_BioCyclorama", bm_c, [mat_cyc], col, smooth=True)

    # Sculpted undulating organic phospholipid cell-membrane floor directly beneath the COX-2 enzymes!
    bm_m = bmesh.new()
    mx_n, my_n = 36, 26
    mgrid: list[list[bmesh.types.BMVert]] = []
    for xi in range(mx_n + 1):
        ux = (xi / float(mx_n)) - 0.5
        xv = ox + ux * 2.4
        row_m: list[bmesh.types.BMVert] = []
        for yi in range(my_n + 1):
            uy = (yi / float(my_n)) - 0.5
            yv = oy + 0.15 + uy * 1.8
            rip = 0.028 * math.sin(xv * 5.2) * math.cos(yv * 4.8) + 0.015 * math.sin(xv * 11.0 + yv * 9.0)
            zv = oz - 0.26 + rip - 0.06 * (ux * ux + uy * uy)
            row_m.append(bm_m.verts.new((xv, yv, zv)))
        mgrid.append(row_m)
    for xi in range(mx_n):
        for yi in range(my_n):
            bm_m.faces.new((mgrid[xi][yi], mgrid[xi + 1][yi], mgrid[xi + 1][yi + 1], mgrid[xi][yi + 1])).material_index = 0
    _link_mesh("Env_StageC_CellMembraneFloor", bm_m, [mat_mem], col, smooth=True)

    # 6 soft out-of-focus bioluminescent cellular bokeh discs behind the COX-2 arena (lush parallax depth!)
    bokeh_specs = [
        ("Env_StageC_Bokeh_0", (ox - 0.64, oy + 1.32, oz + 0.42), 0.13, (0.95, 0.24, 0.22), 0.44),
        ("Env_StageC_Bokeh_1", (ox + 0.62, oy + 1.36, oz + 0.34), 0.15, (0.18, 0.66, 0.96), 0.40),
        ("Env_StageC_Bokeh_2", (ox - 0.38, oy + 1.28, oz - 0.24), 0.11, (1.00, 0.72, 0.24), 0.42),
        ("Env_StageC_Bokeh_3", (ox + 0.44, oy + 1.34, oz - 0.20), 0.12, (0.92, 0.22, 0.32), 0.38),
        ("Env_StageC_Bokeh_4", (ox + 0.05, oy + 1.38, oz + 0.56), 0.16, (0.20, 0.60, 0.94), 0.34),
        ("Env_StageC_Bokeh_5", (ox - 0.16, oy + 1.35, oz + 0.12), 0.10, (1.00, 0.68, 0.22), 0.36),
    ]
    for b_name, b_loc, b_rad, b_rgb, b_str in bokeh_specs:
        mat_bk, _ = M.make_additive_glow_mat(f"Mat_{b_name}", b_rgb, strength=b_str)
        bm_bk = bmesh.new()
        bmesh.ops.create_circle(bm_bk, cap_ends=True, segments=26, radius=b_rad)
        bmesh.ops.transform(
            bm_bk,
            matrix=Matrix.Translation(b_loc) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            verts=bm_bk.verts,
        )
        bk_obj = _link_mesh(b_name, bm_bk, [mat_bk], col, smooth=True)
        bk_obj.visible_shadow = False

    # Sculpted 36.0 W directional molecular rig (`<= 40.0 W` budget — crisp beveled protein helices & sparkling gold key!)
    _add_area_light("Light_StageC_WarmGoldKey", col, (ox + 0.58, oy - 0.74, oz + 0.62), (ox, oy, oz), 13.5, (1.00, 0.82, 0.56), 0.42, 0.32)
    _add_area_light("Light_StageC_SapphireRim", col, (ox - 0.66, oy + 0.48, oz + 0.58), (ox, oy, oz), 12.0, (0.28, 0.82, 1.00), 0.48, 0.34)
    _add_area_light("Light_StageC_CrimsonUnder", col, (ox, oy + 0.32, oz - 0.38), (ox, oy, oz), 6.5, (1.00, 0.24, 0.16), 0.36, 0.26, diffuse_fac=0.60, specular_fac=1.30)
    _add_area_light("Light_StageC_KeyCatchlight", col, (ox - 0.24, oy - 0.68, oz - 0.24), (ox, oy, oz), 4.0, (1.00, 0.92, 0.72), 0.26, 0.20, diffuse_fac=0.14, specular_fac=1.85)


def build_environment(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _setup_world_atmosphere()
    _build_living_room_stage_a(col, total_frames=total_frames)
    _build_bloodstream_stage_b(col, total_frames=total_frames)
    _build_molecular_stage_c(col)
