"""
hero_joint_asset.py — V14 Anti-Toy Multi-Part Anatomical Hand & Macro MCP Joint Cutaway
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Zero primitive boxes/cylinders! Builds 3 hero anatomical assemblies:
  1. Stage A Hero Macro Two-Handed Knuckle-Cracking Assembly (`HAND_HERO_WORLD`):
     - Sculpted multi-segment right & left hands with knuckle creases, tapered phalanges, distinct
       fingernails, internal articulated cortical finger bones + glistening cartilage joints!
     - Skin transitions smoothly from photoreal 3-layer SSS skin -> hollow Fresnel Ice-Cyan X-Ray
       during Beat 1 (`f=132..245`) so viewers visually see bones are NOT grinding together!
  2. Stage B 1:1 Macro Synovial MCP Joint Chamber (`JOINT_STAGE_ORIGIN`):
     - Multi-part anatomical **Metacarpal Head** (bulbous condylar head, side epicondyles, cortical shaft)
       and opposing **Proximal Phalanx Base** (concave glenoid articular cup + shaft).
     - Conforming **Pearlescent Articular Hyaline Cartilage Caps** on both bone surfaces.
     - Cutaway **Fibrous Synovial Capsule & Collateral Ligament Bands** wrapping the chamber.
     - Luminous **Golden-Amber Synovial Fluid Pocket** enclosing **48 animated dissolved CO2 micro-bubbles**
       that swirl gently in Beat 2, rush violently inward during Beat 3 tribonucleation, and scatter back in Beat 5!
     - Hero **Iridescent Refractive Cavitation Bubble** driven by exact Kawchuk (2015) + Chandran Suja (2018)
       partial-collapse physics from `knuckle_contract.bubble_state_at(f)`!
  3. Stage C Beat 6 Side-by-Side 60-Year Left vs. Right X-Ray Hands (`DUAL_STAGE_ORIGIN`):
     - Left Hand (cracked 60 years) & Right Hand (control) side by side in hollow ice-cyan X-ray
       revealing identical, pristine emerald-glowing healthy cartilage on every single MCP knuckle!
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M


def _make_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], col: bpy.types.Collection, smooth: bool = True) -> bpy.types.Object:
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
    segs: int = 24,
    mat_idx: int = 0,
    cap_start: bool = True,
    cap_end: bool = True,
    axis: str = "X",
) -> None:
    """Sculpt an organic multi-section bone/finger loft along X or Z with elliptical cross-sections `(center, rx, ry)`."""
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


def _build_bone_metacarpal(name: str, mat_bone: bpy.types.Material, mat_cart: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """
    Anatomical Left-side Metacarpal Bone (`X <= 0`) with tapered diaphysis shaft, flaring condylar head,
    lateral epicondyle bumps, and a glistening convex hyaline cartilage cap (`mat_idx=1`) at `X ≈ 0`!
    """
    bm = bmesh.new()
    # Shaft + flared condylar head along +X (ending at X = -0.012 where cartilage cap begins)
    bone_rings = [
        (Vector((-0.44, 0.0, 0.0)), 0.056, 0.052),
        (Vector((-0.34, 0.0, 0.0)), 0.045, 0.042),
        (Vector((-0.24, 0.0, 0.0)), 0.044, 0.043),
        (Vector((-0.15, 0.0, 0.0)), 0.056, 0.058),
        (Vector((-0.09, 0.0, 0.002)), 0.078, 0.084),
        (Vector((-0.05, 0.0, 0.002)), 0.085, 0.092),
        (Vector((-0.024, 0.0, 0.0)), 0.074, 0.080),
        (Vector((-0.012, 0.0, 0.0)), 0.056, 0.060),
    ]
    _add_lofted_tube(bm, bone_rings, segs=32, mat_idx=0, cap_start=True, cap_end=True, axis="X")

    # Sculpted lateral epicondyle ridges for unmistakable real bone silhouette
    for sy in (-0.072, +0.072):
        bmesh.ops.create_uvsphere(
            bm, u_segments=16, v_segments=12, radius=1.0,
            matrix=Matrix.Translation((-0.078, sy, -0.006)) @ Matrix.Diagonal((0.032, 0.018, 0.028, 1.0)),
        )

    # Convex Pearlescent Articular Hyaline Cartilage Cap wrapping the distal metacarpal condyle!
    cart_rings = [
        (Vector((-0.042, 0.0, 0.0)), 0.088, 0.095),
        (Vector((-0.022, 0.0, 0.0)), 0.081, 0.088),
        (Vector((-0.006, 0.0, 0.0)), 0.064, 0.069),
        (Vector((+0.004, 0.0, 0.0)), 0.036, 0.040),
        (Vector((+0.008, 0.0, 0.0)), 0.010, 0.012),
    ]
    _add_lofted_tube(bm, cart_rings, segs=32, mat_idx=1, cap_start=False, cap_end=True, axis="X")

    return _make_obj(name, bm, [mat_bone, mat_cart], col, smooth=True)


def _build_bone_phalanx(name: str, mat_bone: bpy.types.Material, mat_cart: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """
    Anatomical Right-side Proximal Phalanx (`X >= 0`) with concave glenoid base cup + cartilage rim + slender shaft!
    """
    bm = bmesh.new()
    # Concave articular cartilage rim (mat_idx=1) facing -X toward the metacarpal head
    cart_rings = [
        (Vector((-0.004, 0.0, 0.0)), 0.012, 0.014),
        (Vector((-0.009, 0.0, 0.0)), 0.044, 0.048),
        (Vector((-0.014, 0.0, 0.0)), 0.076, 0.082),
        (Vector((+0.006, 0.0, 0.0)), 0.084, 0.090),
        (Vector((+0.022, 0.0, 0.0)), 0.078, 0.084),
    ]
    _add_lofted_tube(bm, cart_rings, segs=32, mat_idx=1, cap_start=True, cap_end=False, axis="X")

    # Phalanx base flare tapering into finger bone shaft along +X
    bone_rings = [
        (Vector((+0.018, 0.0, 0.0)), 0.076, 0.082),
        (Vector((+0.042, 0.0, 0.0)), 0.080, 0.086),
        (Vector((+0.092, 0.0, 0.0)), 0.056, 0.060),
        (Vector((+0.165, 0.0, 0.0)), 0.044, 0.046),
        (Vector((+0.275, 0.0, 0.0)), 0.040, 0.041),
        (Vector((+0.390, 0.0, 0.0)), 0.046, 0.044),
    ]
    _add_lofted_tube(bm, bone_rings, segs=32, mat_idx=0, cap_start=True, cap_end=True, axis="X")
    return _make_obj(name, bm, [mat_bone, mat_cart], col, smooth=True)


def _build_cutaway_synovial_capsule(
    name: str,
    mat_capsule: bpy.types.Material,
    mat_fluid: bpy.types.Material,
    col: bpy.types.Collection,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Build a half-cutaway fibrous synovial capsule sleeve (open on the camera-facing `-Y` side so viewers
    look cleanly inside!) + glowing translucent golden synovial fluid chamber!
    """
    # 1. Fibrous Synovial Capsule cutaway shell (open -130..+130 deg on front -Y face -> razor clear interior view!)
    bm_cap = bmesh.new()
    xs = [-0.125, -0.085, -0.040, 0.0, 0.040, 0.085, 0.125]
    rads = [0.092, 0.106, 0.118, 0.122, 0.118, 0.106, 0.092]
    n_arc = 22
    arc_angles = [math.radians(-45.0 + (270.0 * k) / (n_arc - 1)) for k in range(n_arc)]
    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []
    thick = 0.011
    for x, r in zip(xs, rads):
        row_o, row_i = [], []
        for ang in arc_angles:
            cy, cz = math.cos(ang), math.sin(ang)
            row_o.append(bm_cap.verts.new((x, r * cy, r * cz)))
            row_i.append(bm_cap.verts.new((x, (r - thick) * cy, (r - thick) * cz)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    for ix in range(len(xs) - 1):
        for ia in range(n_arc - 1):
            bm_cap.faces.new((outer_grid[ix][ia], outer_grid[ix + 1][ia], outer_grid[ix + 1][ia + 1], outer_grid[ix][ia + 1]))
            bm_cap.faces.new((inner_grid[ix][ia + 1], inner_grid[ix + 1][ia + 1], inner_grid[ix + 1][ia], inner_grid[ix][ia]))
        # Stitch cutaway rim lips along front edges
        bm_cap.faces.new((outer_grid[ix][0], inner_grid[ix][0], inner_grid[ix + 1][0], outer_grid[ix + 1][0]))
        bm_cap.faces.new((outer_grid[ix][-1], outer_grid[ix + 1][-1], inner_grid[ix + 1][-1], inner_grid[ix][-1]))

    cap_obj = _make_obj(f"{name}_Capsule", bm_cap, [mat_capsule], col, smooth=True)
    cap_obj.visible_shadow = False

    # 2. Translucent Golden-Amber Synovial Fluid Chamber nested cleanly inside capsule
    bm_fl = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm_fl, u_segments=28, v_segments=20, radius=1.0,
        matrix=Matrix.Diagonal((0.088, 0.098, 0.102, 1.0)),
    )
    fluid_obj = _make_obj(f"{name}_SynovialFluid", bm_fl, [mat_fluid], col, smooth=True)
    fluid_obj.visible_shadow = False
    return cap_obj, fluid_obj


def _build_macro_joint_stage_b(col: bpy.types.Collection, total_frames: int) -> dict[str, bpy.types.Object]:
    """Assemble & animate the complete 1:1 Macro Synovial MCP Joint Cutaway at `JOINT_STAGE_ORIGIN`."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    root = bpy.data.objects.new("Hero_MacroJoint_Root", None)
    root.location = Vector((ox, oy, oz))
    col.objects.link(root)

    mat_bone = M.make_cortical_bone_mat("Mat_Macro_CorticalBone", obj_coord=root)
    mat_cart = M.make_hyaline_cartilage_mat("Mat_Macro_HyalineCartilage", obj_coord=root)
    mat_capsule = M.make_synovial_capsule_mat("Mat_Macro_SynovialCapsule", obj_coord=root)
    mat_fluid = M.make_synovial_fluid_mat("Mat_Macro_SynovialFluid", obj_coord=root)
    mat_bubble, val_bub_glow = M.make_cavitation_bubble_mat("Mat_Macro_CavitationBubble")
    mat_gas_dot, _ = M.make_additive_glow_mat("Mat_Macro_DissolvedCO2", (0.58, 0.94, 1.00), strength=1.55)

    meta_obj = _build_bone_metacarpal("Hero_Macro_Metacarpal", mat_bone, mat_cart, col)
    phal_obj = _build_bone_phalanx("Hero_Macro_Phalanx", mat_bone, mat_cart, col)
    cap_obj, fluid_obj = _build_cutaway_synovial_capsule("Hero_Macro", mat_capsule, mat_fluid, col)

    for ch in (meta_obj, phal_obj, cap_obj, fluid_obj):
        ch.parent = root

    # Hero Multi-Layer Cavitation Bubble (outer refractive meniscus + subtle inner glow core)
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=32, v_segments=24, radius=1.0)
    bubble_obj = _make_obj("Hero_Macro_CavitationBubble", bm_b, [mat_bubble], col, smooth=True)
    bubble_obj.parent = root
    bubble_obj.visible_shadow = False

    # 48 Dissolved CO2 micro-gas spheres swirling in fluid & rushing into cavitation cavity on tribonucleation!
    gas_objs: list[bpy.types.Object] = []
    gas_seeds: list[tuple[float, float, float, float]] = []
    bm_g_proto = bmesh.new()
    bmesh.ops.create_icosphere(bm_g_proto, subdivisions=2, radius=0.0042)
    mesh_gas = bpy.data.meshes.new("Hero_Macro_GasDot_Mesh")
    mesh_gas.materials.append(mat_gas_dot)
    bm_g_proto.to_mesh(mesh_gas)
    bm_g_proto.free()
    for p in mesh_gas.polygons:
        p.use_smooth = True

    for i in range(48):
        phi = (i * 2.399963) % (2.0 * math.pi)
        rad = 0.026 + 0.062 * ((i * 0.618034) % 1.0)
        x_off = ((i % 7) - 3.0) * 0.011
        spd = 0.45 + 0.55 * ((i % 5) / 4.0)
        gas_seeds.append((phi, rad, x_off, spd))
        gobj = bpy.data.objects.new(f"Hero_Macro_GasCO2_{i:02d}", mesh_gas)
        gobj.parent = root
        gobj.visible_shadow = False
        col.objects.link(gobj)
        gas_objs.append(gobj)

    # Keyframe bone separation, capsule stretch, cavitation bubble collapse, and dissolved CO2 swarm
    kfs = sorted(
        set(range(280, 1550, 6))
        | set(range(820, 900, 2))
        | set(range(1032, 1110, 1))  # 1-frame razor density on partial bubble collapse climax!
        | {1, 286, 610, 825, 1050, 1256, 1540, total_frames}
    )
    for f in kfs:
        ff = float(f)
        gap = C.joint_gap_at(ff)
        half_g = 0.5 * gap
        # Metacarpal pulls slightly -X, Proximal Phalanx pulls +X + slight physiological flexion tilt!
        flex_rad = math.radians(14.0 * C.smootherstep(635.0, 910.0, ff) * (1.0 - 0.55 * C.smootherstep(1180.0, 1480.0, ff)))
        meta_obj.location = Vector((-half_g, 0.0, 0.0))
        meta_obj.keyframe_insert("location", frame=f)

        phal_obj.location = Vector((+half_g, 0.0, -0.012 * math.sin(flex_rad)))
        phal_obj.rotation_euler = Euler((0.0, flex_rad, 0.0), "XYZ")
        phal_obj.keyframe_insert("location", frame=f)
        phal_obj.keyframe_insert("rotation_euler", frame=f)

        # Synovial capsule & fluid stretch smoothly with joint gap (Poisson inward necking under vacuum!)
        stretch_x = 1.0 + (gap - C.JOINT_GAP_REST) * 5.2
        neck_yz = 1.0 - (gap - C.JOINT_GAP_REST) * 1.15
        cap_obj.scale = Vector((stretch_x, neck_yz, neck_yz))
        cap_obj.keyframe_insert("scale", frame=f)
        fluid_obj.scale = Vector((stretch_x * 1.04, neck_yz * 0.96, neck_yz * 0.96))
        fluid_obj.keyframe_insert("scale", frame=f)

        # Cavitation bubble physics (Kawchuk 2015 + Chandran Suja 2018 partial collapse!)
        bst = C.bubble_state_at(ff)
        r_b = bst["radius"]
        # Subtle high-frequency ellipsoid wobble during collapse oscillation
        osc = 0.14 * bst["collapse_impulse"] * math.sin((ff - 1038.0) * 1.35)
        bubble_obj.scale = Vector((r_b * (1.0 + osc), r_b * (1.0 - 0.5 * osc), r_b * (1.0 - 0.5 * osc)))
        bubble_obj.keyframe_insert("scale", frame=f)
        val_bub_glow.outputs[0].default_value = bst["glow"]
        val_bub_glow.outputs[0].keyframe_insert("default_value", frame=f)

    # Animate dissolved CO2 micro-bubbles (sparse 12f baseline + dense 3f nucleation rush -> fast build!)
    gas_kfs = sorted(set(range(286, 1545, 12)) | set(range(805, 895, 3)) | {286, 825, 1050, 1275, 1540})
    for f in gas_kfs:
        ff = float(f)
        t_s = ff / float(C.FPS)
        # u_rush = 1 when gas condenses into the cavitation bubble (825..1255), returning to 0 as gas re-dissolves in Beat 5!
        u_rush = C.smootherstep(812.0, 880.0, ff) * (1.0 - C.smootherstep(1285.0, 1520.0, ff))
        for gobj, (phi0, rad0, x0, spd) in zip(gas_objs, gas_seeds):
            ang = phi0 + t_s * spd * 1.15
            rad = C.lerp(rad0, 0.008 + 0.010 * (rad0 / 0.088), u_rush * 0.85)
            gx = C.lerp(x0, x0 * 0.25, u_rush)
            gy = rad * math.cos(ang)
            gz = rad * math.sin(ang)
            sc = C.lerp(1.0, 0.22, u_rush)
            gobj.location = Vector((gx, gy, gz))
            gobj.scale = Vector((sc, sc, sc))
            gobj.keyframe_insert("location", frame=f)
            gobj.keyframe_insert("scale", frame=f)

    return {"root": root, "metacarpal": meta_obj, "phalanx": phal_obj, "bubble": bubble_obj}


def _build_detailed_anatomical_hand(
    name: str,
    col: bpy.types.Collection,
    mat_skin: bpy.types.Material,
    mat_nail: bpy.types.Material,
    mat_bone: bpy.types.Material,
    mat_cart: bpy.types.Material,
    handedness: float = 1.0,
    bend_index: bool = True,
) -> dict[str, Any]:
    """
    Build a high-detail articulated anatomical hand (palm + 5 tapered multi-segment fingers + fingernails
    + internal cortical metacarpals & phalanges + glowing hyaline cartilage MCP knuckles!).
    Used in Stage A (Beat 1 macro knuckle press + X-ray sweep) AND Stage C (Beat 6 60-year dual comparison!).
    """
    root = bpy.data.objects.new(f"{name}_Root", None)
    col.objects.link(root)

    # 1. Sculpted Palm & Wrist (organic tapered contours + knuckle ridge bumps, zero boxy slabs!)
    bm_palm = bmesh.new()
    palm_rings = [
        (Vector((0.0, 0.0, -0.068)), 0.030, 0.020),
        (Vector((0.0, 0.0, -0.032)), 0.038, 0.019),
        (Vector((0.0, 0.0, +0.005)), 0.045, 0.017),
        (Vector((0.0, 0.0, +0.038)), 0.044, 0.016),
        (Vector((0.0, 0.0, +0.052)), 0.036, 0.013),
    ]
    _add_lofted_tube(bm_palm, palm_rings, segs=24, mat_idx=0, cap_start=True, cap_end=True, axis="Z")
    # Internal metacarpal bones inside palm (visible when X-ray sweeps!)
    bm_pbones = bmesh.new()
    finger_specs = [
        ("Index",  -0.028 * handedness, 0.050, 0.088, 0.0092),
        ("Middle", -0.009 * handedness, 0.052, 0.096, 0.0095),
        ("Ring",   +0.010 * handedness, 0.050, 0.089, 0.0090),
        ("Pinky",  +0.027 * handedness, 0.045, 0.072, 0.0078),
    ]
    for _, fx, fz, _, fr in finger_specs:
        _add_lofted_tube(
            bm_pbones,
            [
                (Vector((fx * 0.72, 0.0, -0.022)), fr * 0.56, fr * 0.52),
                (Vector((fx * 0.88, 0.0, +0.012)), fr * 0.48, fr * 0.46),
                (Vector((fx, 0.0, fz - 0.006)), fr * 0.76, fr * 0.74),
            ],
            segs=16, mat_idx=0, axis="Z",
        )
        # MCP Articular Hyaline Cartilage Cap right at the knuckle!
        bmesh.ops.create_uvsphere(
            bm_pbones, u_segments=14, v_segments=10, radius=1.0,
            matrix=Matrix.Translation((fx, 0.0, fz)) @ Matrix.Diagonal((fr * 0.78, fr * 0.74, fr * 0.58, 1.0)),
        )
        for f in bm_pbones.faces[-140:]:
            if f.calc_center_median().z >= fz - fr * 0.45:
                f.material_index = 1

    palm_skin = _make_obj(f"{name}_PalmSkin", bm_palm, [mat_skin], col, smooth=True)
    palm_skin.parent = root
    palm_bones = _make_obj(f"{name}_PalmBones", bm_pbones, [mat_bone, mat_cart], col, smooth=True)
    palm_bones.parent = root

    # 2. Five articulated fingers (each finger has MCP pivot root -> skin + fingernail + internal phalanx bones!)
    finger_pivots: dict[str, bpy.types.Object] = {}
    for fname, fx, fz, flen, fr in finger_specs:
        piv = bpy.data.objects.new(f"{name}_{fname}_MCP", None)
        piv.location = Vector((fx, 0.0, fz))
        piv.parent = root
        col.objects.link(piv)
        finger_pivots[fname] = piv

        # Finger skin with realistic knuckle crease swells at PIP & DIP + curved fingernail plate
        bm_f = bmesh.new()
        f_rings = [
            (Vector((0.0, 0.0, 0.000)), fr * 1.08, fr * 1.02),
            (Vector((0.0, 0.0, flen * 0.25)), fr * 0.94, fr * 0.90),
            (Vector((0.0, 0.0, flen * 0.48)), fr * 1.02, fr * 0.96),  # PIP knuckle swell
            (Vector((0.0, 0.0, flen * 0.72)), fr * 0.85, fr * 0.82),
            (Vector((0.0, 0.0, flen * 0.86)), fr * 0.80, fr * 0.74),  # DIP knuckle
            (Vector((0.0, 0.0, flen * 0.96)), fr * 0.64, fr * 0.56),
            (Vector((0.0, 0.0, flen * 1.00)), fr * 0.30, fr * 0.24),
        ]
        _add_lofted_tube(bm_f, f_rings, segs=20, mat_idx=0, cap_start=True, cap_end=True, axis="Z")
        # Curved fingernail plate on dorsal (-Y) fingertip
        bmesh.ops.create_uvsphere(
            bm_f, u_segments=12, v_segments=8, radius=1.0,
            matrix=Matrix.Translation((0.0, -fr * 0.66, flen * 0.90)) @ Matrix.Diagonal((fr * 0.62, fr * 0.16, flen * 0.095, 1.0)),
        )
        for face in bm_f.faces:
            if face.calc_center_median().y < -fr * 0.54 and face.calc_center_median().z > flen * 0.80:
                face.material_index = 1
        f_skin = _make_obj(f"{name}_{fname}_Skin", bm_f, [mat_skin, mat_nail], col, smooth=True)
        f_skin.parent = piv

        # Internal 3-segment phalanx bones + glowing cartilage caps inside finger
        bm_fb = bmesh.new()
        for z0, z1, r_scale in ((0.005, flen * 0.45, 0.52), (flen * 0.49, flen * 0.78, 0.44), (flen * 0.82, flen * 0.95, 0.34)):
            _add_lofted_tube(
                bm_fb,
                [
                    (Vector((0.0, 0.0, z0)), fr * r_scale * 1.25, fr * r_scale * 1.15),
                    (Vector((0.0, 0.0, 0.5 * (z0 + z1))), fr * r_scale * 0.82, fr * r_scale * 0.78),
                    (Vector((0.0, 0.0, z1)), fr * r_scale * 1.15, fr * r_scale * 1.08),
                ],
                segs=14, mat_idx=0, axis="Z",
            )
        f_bone = _make_obj(f"{name}_{fname}_Bone", bm_fb, [mat_bone, mat_cart], col, smooth=True)
        f_bone.parent = piv

    # Thumb (angled naturally on radial side)
    tpiv = bpy.data.objects.new(f"{name}_Thumb_MCP", None)
    tpiv.location = Vector((-0.044 * handedness, 0.010, -0.002))
    tpiv.rotation_euler = Euler((math.radians(14.0), math.radians(-38.0 * handedness), math.radians(24.0 * handedness)), "XYZ")
    tpiv.parent = root
    col.objects.link(tpiv)
    bm_t = bmesh.new()
    _add_lofted_tube(
        bm_t,
        [
            (Vector((0.0, 0.0, 0.0)), 0.013, 0.012),
            (Vector((0.0, 0.0, 0.032)), 0.011, 0.010),
            (Vector((0.0, 0.0, 0.058)), 0.0095, 0.0085),
            (Vector((0.0, 0.0, 0.068)), 0.0045, 0.0038),
        ],
        segs=18, mat_idx=0, axis="Z",
    )
    t_skin = _make_obj(f"{name}_Thumb_Skin", bm_t, [mat_skin], col, smooth=True)
    t_skin.parent = tpiv
    finger_pivots["Thumb"] = tpiv

    _ = bend_index
    return {"root": root, "pivots": finger_pivots}


def _build_stage_a_hero_hands(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """
    Stage A (Beat 1): Photoreal two-handed knuckle-cracking close-up at `HAND_HERO_WORLD`!
    Right hand sits horizontal in frame; left thumb & fingers press gently on the right middle/index knuckle
    as skin sweeps smoothly into hollow ice-cyan X-ray (`f=132..245`) revealing intact zero-grinding bones!
    """
    mat_skin_xr, val_xray = M.make_hollow_xray_skin_mat("Mat_HeroHand_SkinXRay", xray_rgb=(0.20, 0.88, 1.00), rim_power=3.5, strength=1.70)
    mat_nail = M.make_3layer_pbr("Mat_HeroHand_Nail", (0.78, 0.62, 0.56), (0.68, 0.50, 0.46), 0.14, 0.28, coat=0.65, sss_weight=0.12)
    mat_bone = M.make_cortical_bone_mat("Mat_HeroHand_Bone")
    mat_cart = M.make_hyaline_cartilage_mat("Mat_HeroHand_Cartilage", healthy_glow_rgb=(0.22, 0.90, 1.00))

    hand_r = _build_detailed_anatomical_hand("Hero_Beat1_RightHand", col, mat_skin_xr, mat_nail, mat_bone, mat_cart, handedness=1.0)
    hand_r["root"].location = Vector((C.HAND_HERO_WORLD[0] - 0.025, C.HAND_HERO_WORLD[1], C.HAND_HERO_WORLD[2] - 0.020))
    hand_r["root"].rotation_euler = Euler((math.radians(78.0), math.radians(-16.0), math.radians(-82.0)), "XYZ")

    # Left hand pressing down/bending the right index/middle fingers with realistic two-handed contact!
    mat_skin_l, _ = M.make_hollow_xray_skin_mat("Mat_HeroHandL_Skin", xray_rgb=(0.20, 0.88, 1.00))
    hand_l = _build_detailed_anatomical_hand("Hero_Beat1_LeftHand", col, mat_skin_l, mat_nail, mat_bone, mat_cart, handedness=-1.0)
    hand_l["root"].location = Vector((C.HAND_HERO_WORLD[0] + 0.078, C.HAND_HERO_WORLD[1] - 0.015, C.HAND_HERO_WORLD[2] + 0.048))
    hand_l["root"].rotation_euler = Euler((math.radians(108.0), math.radians(18.0), math.radians(88.0)), "XYZ")

    for f in sorted(set(range(1, 290, 4)) | {1, 48, 135, 215, 285, total_frames}):
        ff = float(f)
        b_u = C.hand_bend_at(ff)
        xr_u = C.xray_sweep_at(ff)
        val_xray.outputs[0].default_value = xr_u
        val_xray.outputs[0].keyframe_insert("default_value", frame=f)

        # Articulated MCP knuckle flexion on right hand + pressing counter-rotation on left hand
        for fname, deg_max in (("Index", 46.0), ("Middle", 52.0), ("Ring", 44.0), ("Pinky", 36.0)):
            piv = hand_r["pivots"][fname]
            piv.rotation_euler = Euler((math.radians(12.0 + deg_max * b_u), 0.0, 0.0), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=f)

        hand_l["root"].location = Vector((
            C.HAND_HERO_WORLD[0] + 0.080 - 0.014 * b_u,
            C.HAND_HERO_WORLD[1] - 0.012 + 0.010 * b_u,
            C.HAND_HERO_WORLD[2] + 0.048 - 0.022 * b_u,
        ))
        hand_l["root"].keyframe_insert("location", frame=f)
        for fname in ("Index", "Middle", "Ring", "Pinky"):
            lpiv = hand_l["pivots"][fname]
            lpiv.rotation_euler = Euler((math.radians(24.0 + 18.0 * b_u), 0.0, 0.0), "XYZ")
            lpiv.keyframe_insert("rotation_euler", frame=f)

    return {"hand_r": hand_r, "hand_l": hand_l}


def _build_stage_c_dual_hands(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """
    Stage C (Beat 6): Dr. Donald Unger's 60-Year Left vs. Right Hand X-Ray Comparison!
    Both hands displayed side-by-side in crisp hollow ice-cyan X-ray with identical pristine emerald cartilage.
    """
    mat_xr, val_xr = M.make_hollow_xray_skin_mat("Mat_Dual_XRaySkin", xray_rgb=(0.18, 0.86, 1.00), rim_power=3.6, strength=1.55)
    val_xr.outputs[0].default_value = 0.94
    mat_nail = M.make_3layer_pbr("Mat_Dual_Nail", (0.72, 0.86, 0.94), (0.58, 0.74, 0.84), 0.16, 0.28)
    mat_bone = M.make_cortical_bone_mat("Mat_Dual_Bone")
    mat_cart_ok = M.make_hyaline_cartilage_mat("Mat_Dual_HealthyCartilage", healthy_glow_rgb=(0.14, 0.98, 0.68))

    left_h = _build_detailed_anatomical_hand("Dual_60Yr_LeftHand", col, mat_xr, mat_nail, mat_bone, mat_cart_ok, handedness=-1.0)
    right_h = _build_detailed_anatomical_hand("Dual_Control_RightHand", col, mat_xr, mat_nail, mat_bone, mat_cart_ok, handedness=+1.0)

    for f in sorted(set(range(1538, total_frames + 1, 6)) | {1541, 1660, 1795, total_frames}):
        ff = float(f)
        u = C.smootherstep(1541.0, 1800.0, ff)
        yaw = math.radians(C.lerp(-18.0, +18.0, u))
        bob = 0.008 * math.sin(ff * 0.045)

        left_h["root"].location = Vector((C.DUAL_LEFT_HAND_POS[0], C.DUAL_LEFT_HAND_POS[1], C.DUAL_LEFT_HAND_POS[2] + bob))
        left_h["root"].rotation_euler = Euler((math.radians(4.0), 0.0, yaw + math.radians(10.0)), "XYZ")
        left_h["root"].keyframe_insert("location", frame=f)
        left_h["root"].keyframe_insert("rotation_euler", frame=f)

        right_h["root"].location = Vector((C.DUAL_RIGHT_HAND_POS[0], C.DUAL_RIGHT_HAND_POS[1], C.DUAL_RIGHT_HAND_POS[2] - bob))
        right_h["root"].rotation_euler = Euler((math.radians(4.0), 0.0, yaw - math.radians(10.0)), "XYZ")
        right_h["root"].keyframe_insert("location", frame=f)
        right_h["root"].keyframe_insert("rotation_euler", frame=f)

        # Gentle synchronized finger flex at end of Beat 6 feeding smoothly back into Beat 1 loop!
        loop_flex = math.radians(10.0 + 18.0 * C.smootherstep(1710.0, 1800.0, ff))
        for h in (left_h, right_h):
            for fname in ("Index", "Middle", "Ring", "Pinky"):
                piv = h["pivots"][fname]
                piv.rotation_euler = Euler((loop_flex, 0.0, 0.0), "XYZ")
                piv.keyframe_insert("rotation_euler", frame=f)

    return {"left_hand": left_h, "right_hand": right_h}


def build_hero_joint_assets(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    stage_a = _build_stage_a_hero_hands(col, total_frames)
    stage_b = _build_macro_joint_stage_b(col, total_frames)
    stage_c = _build_stage_c_dual_hands(col, total_frames)
    return {"stage_a": stage_a, "stage_b": stage_b, "stage_c": stage_c}
