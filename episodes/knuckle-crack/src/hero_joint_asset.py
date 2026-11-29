"""
hero_joint_asset.py — V14 Full-Finger Anatomical Longitudinal Cutaway (Stage B, Beats 2-5)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Completely rebuilt to eliminate every visual flaw seen in the draft render:
  - ZERO floating procedural cylinder hands (Beat 1 & Beat 6 now use the real 4K rigged MPFB2 human!).
  - 100% CAMERA-FACING `-Y` OPEN CUTAWAY: Outer sculpted finger skin, crimson dermis/tissue cross-section
    wall, and fibrous synovial capsule sweep strictly across the rear `+Y` hemisphere (`-85°..+85°`, where
    `cos(ang) >= +0.087 > 0`), leaving the camera-facing `-Y` half completely open with ZERO blocking wall!
  - INSTANTLY RECOGNIZABLE FINGER ANATOMY: Sculpted dorsal knuckle dome with 3 transverse skin folds,
    palmar pad, crimson anatomical cut-edge rim, pale dorsal/palmar tendons, slender hourglass cortical
    metacarpal & proximal phalanx bone shafts flaring into bulbous knuckle heads, cool ice-blue pearlescent
    hyaline cartilage caps, conforming crystal-clear golden synovial fluid meniscus (NEVER an opaque sphere!),
    and a sharp dark-rimmed refractive CO2 cavitation bubble + 48 swirling dissolved CO2 micro-bubbles!
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M


def _make_obj(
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


def _add_lofted_tube(
    bm: bmesh.types.BMesh,
    rings: list[tuple[Vector, float, float]],
    segs: int = 28,
    mat_idx: int = 0,
    cap_start: bool = True,
    cap_end: bool = True,
    axis: str = "X",
) -> None:
    """Sculpt an organic multi-section bone loft along X or Z with elliptical cross-sections `(center, r1, r2)`."""
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for c, r1, r2 in rings:
        vs: list[bmesh.types.BMVert] = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            ca, sa = math.cos(ang), math.sin(ang)
            if axis == "X":
                p = Vector((c.x, c.y + r1 * ca, c.z + r2 * sa))
            else:
                p = Vector((c.x + r1 * ca, c.y + r2 * sa, c.z))
            vs.append(bm.verts.new(p))
        ring_verts.append(vs)

    for r_i in range(len(ring_verts) - 1):
        a, b = ring_verts[r_i], ring_verts[r_i + 1]
        for s in range(segs):
            s2 = (s + 1) % segs
            f = bm.faces.new((a[s], a[s2], b[s2], b[s]))
            f.material_index = mat_idx

    if cap_start and ring_verts:
        f0 = bm.faces.new(list(reversed(ring_verts[0])))
        f0.material_index = mat_idx
    if cap_end and ring_verts:
        f1 = bm.faces.new(ring_verts[-1])
        f1.material_index = mat_idx


def _build_open_hemisphere_shell(
    bm: bmesh.types.BMesh,
    profiles: list[tuple[float, float, float, float]],
    wall_thick: float,
    arc_deg: tuple[float, float],
    n_arc: int,
    outer_mat: int,
    inner_mat: int,
    cut_rim_mat: int,
    dorsal_wrinkle: bool = False,
) -> None:
    """
    Build a thick anatomical cutaway shell swept strictly over `arc_deg` (`cy = cos(ang), cz = sin(ang)`).
    With `arc_deg = (-85°, +85°)`, ALL vertices have `cy = cos(ang) >= +0.087 > 0` (`+Y` back wall),
    guaranteeing the camera-facing `-Y` side is 100% OPEN with solid anatomical cut-edge rim walls!
    `profiles`: list of `(x, r_y, r_z, z_center)`.
    """
    a0, a1 = arc_deg
    arc_angles = [math.radians(a0 + (a1 - a0) * k / (n_arc - 1)) for k in range(n_arc)]
    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []

    for x, ry, rz, zc in profiles:
        # Subtle sculpted dorsal knuckle skin folds right above MCP joint (`-0.06 <= x <= +0.06`, top `+Z`)
        wrinkle = 0.0
        if dorsal_wrinkle and abs(x) < 0.068:
            env = math.cos((x / 0.068) * math.pi * 0.5) ** 1.5
            wrinkle = 0.0042 * env * math.sin(x * 135.0)

        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        for ang in arc_angles:
            cy, cz = math.cos(ang), math.sin(ang)
            top_mask = max(0.0, cz) ** 2
            ro_y = ry
            ro_z = rz + wrinkle * top_mask
            ri_y = max(0.012, ro_y - wall_thick)
            ri_z = max(0.012, ro_z - wall_thick)
            row_o.append(bm.verts.new((x, ro_y * cy, zc + ro_z * cz)))
            row_i.append(bm.verts.new((x, ri_y * cy, zc + ri_z * cz)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    nx = len(profiles)
    for ix in range(nx - 1):
        for ia in range(n_arc - 1):
            fo = bm.faces.new((outer_grid[ix][ia], outer_grid[ix + 1][ia], outer_grid[ix + 1][ia + 1], outer_grid[ix][ia + 1]))
            fo.material_index = outer_mat
            fi = bm.faces.new((inner_grid[ix][ia + 1], inner_grid[ix + 1][ia + 1], inner_grid[ix + 1][ia], inner_grid[ix][ia]))
            fi.material_index = inner_mat
        # Solid anatomical cross-section cut faces along bottom (-85°) & top (+85°) camera-facing rims!
        fc_bot = bm.faces.new((outer_grid[ix][0], inner_grid[ix][0], inner_grid[ix + 1][0], outer_grid[ix + 1][0]))
        fc_bot.material_index = cut_rim_mat
        fc_top = bm.faces.new((outer_grid[ix][-1], outer_grid[ix + 1][-1], inner_grid[ix + 1][-1], inner_grid[ix][-1]))
        fc_top.material_index = cut_rim_mat

    # Cap proximal (-X) and distal (+X) anatomical slice ends
    for ia in range(n_arc - 1):
        fs = bm.faces.new((outer_grid[0][ia + 1], inner_grid[0][ia + 1], inner_grid[0][ia], outer_grid[0][ia]))
        fs.material_index = cut_rim_mat
        fe = bm.faces.new((outer_grid[-1][ia], inner_grid[-1][ia], inner_grid[-1][ia + 1], outer_grid[-1][ia + 1]))
        fe.material_index = cut_rim_mat


def _build_bone_metacarpal(
    name: str,
    mat_bone: bpy.types.Material,
    mat_cart: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Unmistakable anatomical Left Metacarpal (`X <= 0`):
      - Slender cortical shaft (`r = 0.029 m`) flaring smoothly into a sculpted bulbous knuckle head (`r = 0.056 m`)
      - Distinct lateral epicondyle ridges + wet ice-blue convex hyaline cartilage cap strictly on the joint tip!
    """
    bm = bmesh.new()
    bone_rings = [
        (Vector((-0.36, 0.0, 0.0)), 0.036, 0.034),
        (Vector((-0.26, 0.0, 0.0)), 0.029, 0.028),
        (Vector((-0.18, 0.0, 0.0)), 0.030, 0.030),
        (Vector((-0.115, 0.0, 0.001)), 0.040, 0.042),
        (Vector((-0.072, 0.0, 0.002)), 0.053, 0.056),
        (Vector((-0.042, 0.0, 0.002)), 0.055, 0.058),
        (Vector((-0.020, 0.0, 0.0)), 0.046, 0.049),
        (Vector((-0.008, 0.0, 0.0)), 0.032, 0.034),
    ]
    _add_lofted_tube(bm, bone_rings, segs=32, mat_idx=0, cap_start=True, cap_end=True, axis="X")

    # Subtle sculpted condylar epicondyle facets for real bone geometry
    for sy in (-0.046, +0.046):
        bmesh.ops.create_uvsphere(
            bm, u_segments=14, v_segments=10, radius=1.0,
            matrix=Matrix.Translation((-0.058, sy, -0.004)) @ Matrix.Diagonal((0.024, 0.012, 0.020, 1.0)),
        )

    # Distinct Cool Ice-Blue Articular Hyaline Cartilage Cap hugging ONLY the articulating condyle surface!
    cart_rings = [
        (Vector((-0.032, 0.0, 0.0)), 0.057, 0.060),
        (Vector((-0.016, 0.0, 0.0)), 0.052, 0.055),
        (Vector((-0.004, 0.0, 0.0)), 0.040, 0.043),
        (Vector((+0.004, 0.0, 0.0)), 0.024, 0.026),
        (Vector((+0.007, 0.0, 0.0)), 0.008, 0.009),
    ]
    _add_lofted_tube(bm, cart_rings, segs=32, mat_idx=1, cap_start=False, cap_end=True, axis="X")
    return _make_obj(name, bm, [mat_bone, mat_cart], col, smooth=True)


def _build_bone_phalanx(
    name: str,
    mat_bone: bpy.types.Material,
    mat_cart: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Unmistakable anatomical Right Proximal Phalanx (`X >= 0`):
      - Cupped concave glenoid articular socket capped with pale ice-blue cartilage (`mat_idx=1`)
      - Dramatic anatomical taper down into a slender finger shaft (`r = 0.026 m`) toward the PIP joint!
    """
    bm = bmesh.new()
    cart_rings = [
        (Vector((-0.003, 0.0, 0.0)), 0.009, 0.010),
        (Vector((-0.007, 0.0, 0.0)), 0.029, 0.031),
        (Vector((-0.011, 0.0, 0.0)), 0.050, 0.053),
        (Vector((+0.006, 0.0, 0.0)), 0.054, 0.057),
        (Vector((+0.020, 0.0, 0.0)), 0.048, 0.051),
    ]
    _add_lofted_tube(bm, cart_rings, segs=32, mat_idx=1, cap_start=True, cap_end=False, axis="X")

    bone_rings = [
        (Vector((+0.016, 0.0, 0.0)), 0.048, 0.051),
        (Vector((+0.038, 0.0, 0.0)), 0.050, 0.053),
        (Vector((+0.082, 0.0, 0.0)), 0.034, 0.036),
        (Vector((+0.155, 0.0, 0.0)), 0.026, 0.027),
        (Vector((+0.255, 0.0, 0.0)), 0.025, 0.025),
        (Vector((+0.355, 0.0, 0.0)), 0.032, 0.031),
    ]
    _add_lofted_tube(bm, bone_rings, segs=32, mat_idx=0, cap_start=True, cap_end=True, axis="X")
    return _make_obj(name, bm, [mat_bone, mat_cart], col, smooth=True)


def _build_full_finger_cutaway_housing(
    col: bpy.types.Collection,
    mat_skin: bpy.types.Material,
    mat_fat: bpy.types.Material,
    mat_tissue: bpy.types.Material,
    mat_tendon: bpy.types.Material,
    mat_fluid: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build the 4 layered anatomical cutaway housings strictly on the rear `+Y` hemisphere (`-85°..+85°`):
      1. Outer sculpted finger skin + golden subcutaneous fat cut-edge rim + crimson dermis interior (`Hero_Cutaway_FingerSkin`).
      2. Recessed fibrous synovial capsule + dorsal extensor / palmar flexor tendon cradle (`Hero_Cutaway_Capsule`).
      3. 4 branching crimson anatomical micro-vessels coursing organically along the rear wall (`Hero_Cutaway_Vessels`).
      4. Conforming biconcave golden synovial fluid pocket nestled cleanly between the bone tips (`Hero_Macro_SynovialFluid`).
    """
    # 1. Outer Finger Skin Cutaway (`X = -0.35 .. +0.36`, unmistakable dorsal knuckle bump + transverse folds!)
    bm_skin = bmesh.new()
    skin_profiles = [
        (-0.35, 0.106, 0.102, 0.002),
        (-0.24, 0.102, 0.098, 0.003),
        (-0.14, 0.106, 0.104, 0.005),
        (-0.07, 0.114, 0.116, 0.008),
        (-0.03, 0.118, 0.122, 0.010),  # Dorsal MCP knuckle ridge apex!
        (0.00, 0.119, 0.123, 0.010),
        (0.03, 0.117, 0.120, 0.009),
        (0.07, 0.110, 0.110, 0.005),
        (0.14, 0.098, 0.095, 0.001),
        (0.24, 0.090, 0.086, -0.002),
        (0.35, 0.086, 0.082, -0.003),
    ]
    _build_open_hemisphere_shell(
        bm_skin,
        profiles=skin_profiles,
        wall_thick=0.018,
        arc_deg=C.CUTAWAY_ARC_DEG,  # (-85°, +85°) -> 100% OPEN toward -Y camera!
        n_arc=28,
        outer_mat=0,    # Photoreal finger skin
        inner_mat=2,    # Deep crimson vascular interior
        cut_rim_mat=1,  # Golden-cream subcutaneous hypodermis/fat anatomical cross-section rim!
        dorsal_wrinkle=True,
    )
    skin_obj = _make_obj("Hero_Cutaway_FingerSkin", bm_skin, [mat_skin, mat_fat, mat_tissue], col, smooth=True)

    # 2. Inner Fibrous Synovial Capsule + Dorsal/Palmar Tendon Bands (strictly behind Y > +0.012!)
    bm_cap = bmesh.new()
    cap_profiles = [
        (-0.125, 0.076, 0.078, 0.0),
        (-0.080, 0.084, 0.086, 0.0),
        (-0.035, 0.090, 0.092, 0.0),
        (0.000, 0.092, 0.094, 0.0),
        (0.035, 0.090, 0.092, 0.0),
        (0.080, 0.084, 0.086, 0.0),
        (0.125, 0.076, 0.078, 0.0),
    ]
    _build_open_hemisphere_shell(
        bm_cap,
        profiles=cap_profiles,
        wall_thick=0.009,
        arc_deg=(-80.0, +80.0),
        n_arc=22,
        outer_mat=0,    # Fibrous pearl-rose tendon/ligament sheath
        inner_mat=1,    # Crimson synovial membrane lining
        cut_rim_mat=0,
        dorsal_wrinkle=False,
    )
    # Dorsal extensor tendon & palmar flexor tendon ribbons hugging top/bottom of rear wall
    for z_tend in (+0.088, -0.084):
        bmesh.ops.create_cube(
            bm_cap,
            size=1.0,
            matrix=Matrix.Translation((0.0, 0.026, z_tend)) @ Matrix.Diagonal((0.68, 0.034, 0.011, 1.0)),
        )
    cap_obj = _make_obj("Hero_Cutaway_Capsule", bm_cap, [mat_tendon, mat_tissue], col, smooth=True)

    # 3. Branching Crimson Vascular Capillary Micro-Vessels hugging rear inner tissue wall (`Y > +0.06`)
    bm_v = bmesh.new()
    for vi, (z_off, amp_z, phase) in enumerate(((+0.056, 0.012, 0.3), (-0.052, 0.014, 1.9), (+0.026, 0.009, 3.1), (-0.024, 0.010, 4.4))):
        v_rings: list[tuple[Vector, float, float]] = []
        for s in range(18):
            u = s / 17.0
            vx = C.lerp(-0.30, +0.30, u)
            vz = z_off + amp_z * math.sin(u * 8.5 + phase)
            r_rad = 0.080 if abs(vx) < 0.12 else 0.072
            vy = math.sqrt(max(0.001, r_rad * r_rad - vz * vz * 0.72)) + 0.008
            rad_v = 0.0026 * (1.0 - 0.32 * abs(u - 0.5))
            v_rings.append((Vector((vx, vy, vz)), rad_v, rad_v))
        _add_lofted_tube(bm_v, v_rings, segs=8, mat_idx=0, cap_start=True, cap_end=True, axis="X")
    vessels_obj = _make_obj("Hero_Cutaway_Vessels", bm_v, [mat_tissue], col, smooth=True)

    # 4. Sculpted Biconcave Golden-Amber Synovial Fluid Meniscus (conforms strictly inside joint gap!)
    bm_fl = bmesh.new()
    fl_rings = [
        (Vector((-0.052, 0.012, 0.0)), 0.044, 0.054),
        (Vector((-0.024, 0.010, 0.0)), 0.050, 0.064),
        (Vector((0.000, 0.008, 0.0)), 0.052, 0.068),
        (Vector((+0.024, 0.010, 0.0)), 0.050, 0.064),
        (Vector((+0.052, 0.012, 0.0)), 0.044, 0.054),
    ]
    _add_lofted_tube(bm_fl, fl_rings, segs=28, mat_idx=0, cap_start=True, cap_end=True, axis="X")
    for v in bm_fl.verts:
        if v.co.y < -0.014:
            v.co.y = -0.014
    fluid_obj = _make_obj("Hero_Macro_SynovialFluid", bm_fl, [mat_fluid], col, smooth=True)
    fluid_obj.visible_shadow = False

    return skin_obj, cap_obj, vessels_obj, fluid_obj


def _build_macro_joint_stage_b(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """Assemble & animate the complete Full-Finger Anatomical Cutaway at `JOINT_STAGE_ORIGIN`."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    root = bpy.data.objects.new("Hero_MacroJoint_Root", None)
    root.location = Vector((ox, oy, oz))
    col.objects.link(root)

    mat_bone = M.make_cortical_bone_mat("Mat_Macro_CorticalBone", obj_coord=root)
    mat_cart = M.make_hyaline_cartilage_mat("Mat_Macro_HyalineCartilage", obj_coord=root)
    mat_skin = M.make_cutaway_skin_mat("Mat_Macro_FingerSkin", obj_coord=root)
    mat_fat = M.make_3layer_pbr(
        "Mat_Macro_SubcutFat", (0.80, 0.58, 0.28), (0.62, 0.40, 0.16),
        rough_lo=0.26, rough_hi=0.44, coat=0.45, sss_weight=0.18,
        noise_scale=36.0, bump_scale=150.0, bump_strength=0.18, obj_coord=root,
    )
    mat_tissue = M.make_cutaway_tissue_mat("Mat_Macro_CutawayTissue", obj_coord=root)
    mat_tendon = M.make_tendon_ligament_mat("Mat_Macro_TendonCapsule", obj_coord=root)
    mat_fluid = M.make_synovial_fluid_mat("Mat_Macro_SynovialFluid", obj_coord=root)
    mat_bubble, val_bub_glow = M.make_cavitation_bubble_mat("Mat_Macro_CavitationBubble")
    mat_gas_dot, _ = M.make_additive_glow_mat("Mat_Macro_DissolvedCO2", (0.36, 0.92, 1.00), strength=1.45)

    meta_obj = _build_bone_metacarpal("Hero_Macro_Metacarpal", mat_bone, mat_cart, col)
    phal_obj = _build_bone_phalanx("Hero_Macro_Phalanx", mat_bone, mat_cart, col)
    skin_obj, cap_obj, vessels_obj, fluid_obj = _build_full_finger_cutaway_housing(
        col, mat_skin, mat_fat, mat_tissue, mat_tendon, mat_fluid,
    )

    for ch in (meta_obj, phal_obj, skin_obj, cap_obj, vessels_obj, fluid_obj):
        ch.parent = root

    # High-Contrast Refractive CO2 Cavitation Bubble centered squarely in the open synovial gap!
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=32, v_segments=24, radius=1.0)
    bubble_obj = _make_obj("Hero_Macro_CavitationBubble", bm_b, [mat_bubble], col, smooth=True)
    bubble_obj.parent = root
    bubble_obj.location = Vector((0.0, -0.004, 0.0))
    bubble_obj.visible_shadow = False

    # 48 crisp dissolved CO2 micro-bubbles swirling strictly inside the golden fluid chamber!
    gas_objs: list[bpy.types.Object] = []
    gas_seeds: list[tuple[float, float, float, float]] = []
    bm_g_proto = bmesh.new()
    bmesh.ops.create_icosphere(bm_g_proto, subdivisions=2, radius=0.0028)
    mesh_gas = bpy.data.meshes.new("Hero_Macro_GasDot_Mesh")
    mesh_gas.materials.append(mat_gas_dot)
    bm_g_proto.to_mesh(mesh_gas)
    bm_g_proto.free()
    for p in mesh_gas.polygons:
        p.use_smooth = True

    for i in range(48):
        phi = (i * 2.399963) % (2.0 * math.pi)
        rad = 0.016 + 0.040 * ((i * 0.618034) % 1.0)
        x_off = ((i % 7) - 3.0) * 0.0085
        spd = 0.45 + 0.55 * ((i % 5) / 4.0)
        gas_seeds.append((phi, rad, x_off, spd))
        gobj = bpy.data.objects.new(f"Hero_Macro_GasCO2_{i:02d}", mesh_gas)
        gobj.parent = root
        gobj.visible_shadow = False
        col.objects.link(gobj)
        gas_objs.append(gobj)

    # Keyframe bone separation, skin/capsule elastic stretch, fluid pocket, & cavitation partial collapse!
    kfs = sorted(
        set(range(280, 1550, 6))
        | set(range(820, 900, 2))
        | set(range(1032, 1110, 1))
        | {1, 286, 610, 825, 1050, 1256, 1540, total_frames}
    )
    for f in kfs:
        ff = float(f)
        gap = C.joint_gap_at(ff)
        half_g = 0.5 * gap
        flex_rad = math.radians(11.0 * C.smootherstep(635.0, 910.0, ff) * (1.0 - 0.55 * C.smootherstep(1180.0, 1480.0, ff)))

        meta_obj.location = Vector((-half_g, 0.0, 0.0))
        meta_obj.keyframe_insert("location", frame=f)

        phal_obj.location = Vector((+half_g, 0.0, -0.008 * math.sin(flex_rad)))
        phal_obj.rotation_euler = Euler((0.0, flex_rad, 0.0), "XYZ")
        phal_obj.keyframe_insert("location", frame=f)
        phal_obj.keyframe_insert("rotation_euler", frame=f)

        # Elastic Poisson inward necking of capsule & outer finger skin under negative pressure!
        d_gap = max(0.0, gap - C.JOINT_GAP_REST)
        stretch_cap = 1.0 + d_gap * 4.8
        neck_cap = 1.0 - d_gap * 1.10
        cap_obj.scale = Vector((stretch_cap, neck_cap, neck_cap))
        cap_obj.keyframe_insert("scale", frame=f)

        skin_obj.scale = Vector((1.0 + d_gap * 1.15, 1.0 - d_gap * 0.45, 1.0 - d_gap * 0.45))
        skin_obj.keyframe_insert("scale", frame=f)

        # Fluid pocket widens strictly matching the exact inter-cartilage gap!
        fl_sx = max(0.65, (gap + 0.048) / 0.095)
        fluid_obj.scale = Vector((fl_sx, neck_cap * 0.96, neck_cap * 0.96))
        fluid_obj.keyframe_insert("scale", frame=f)

        # Cavitation bubble partial collapse & persistent residual cavity
        bst = C.bubble_state_at(ff)
        r_b = bst["radius"]
        osc = 0.14 * bst["collapse_impulse"] * math.sin((ff - 1038.0) * 1.35)
        bubble_obj.scale = Vector((r_b * (1.0 + osc), r_b * (1.0 - 0.5 * osc), r_b * (1.0 - 0.5 * osc)))
        bubble_obj.keyframe_insert("scale", frame=f)
        val_bub_glow.outputs[0].default_value = bst["glow"]
        val_bub_glow.outputs[0].keyframe_insert("default_value", frame=f)

    # Animate dissolved CO2 micro-bubbles rushing into the cavitation bubble during tribonucleation!
    gas_kfs = sorted(set(range(286, 1545, 12)) | set(range(805, 895, 3)) | {286, 825, 1050, 1275, 1540})
    for f in gas_kfs:
        ff = float(f)
        t_s = ff / float(C.FPS)
        u_rush = C.smootherstep(812.0, 880.0, ff) * (1.0 - C.smootherstep(1285.0, 1520.0, ff))
        for gobj, (phi0, rad0, x0, spd) in zip(gas_objs, gas_seeds):
            ang = phi0 + t_s * spd * 1.15
            rad = C.lerp(rad0, 0.006 + 0.008 * (rad0 / 0.056), u_rush * 0.85)
            gx = C.lerp(x0, x0 * 0.22, u_rush)
            gy = 0.008 + rad * 0.55 * math.cos(ang)
            gz = rad * math.sin(ang)
            sc = C.lerp(1.0, 0.24, u_rush)
            gobj.location = Vector((gx, gy, gz))
            gobj.scale = Vector((sc, sc, sc))
            gobj.keyframe_insert("location", frame=f)
            gobj.keyframe_insert("scale", frame=f)

    return {
        "root": root,
        "metacarpal": meta_obj,
        "phalanx": phal_obj,
        "skin": skin_obj,
        "capsule": cap_obj,
        "fluid": fluid_obj,
        "bubble": bubble_obj,
    }


def build_hero_joint_assets(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Build Stage B Full-Finger Anatomical Cutaway (Stage A & C hands are now the real 4K MPFB2 human!)."""
    stage_b = _build_macro_joint_stage_b(col, total_frames)
    return {"stage_b": stage_b}
