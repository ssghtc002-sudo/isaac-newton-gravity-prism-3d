"""
heli_mechanisms.py — 1:1 Dorsal X-Ray 12-Sprag Freewheeling Clutch + Botanical 3D Maple Samara (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

Two signature physical science mechanisms:
  1. `1:1 Dorsal 12-Sprag Freewheeling Clutch` (parented strictly inside `Heli_Root` at `(0.00, -0.35, +1.96)`
     directly beneath the rotor mast and right above the pilots' helmets!):
       - Seized crimson turbine bevel gear & horizontal drive shaft (`C.engine_shaft_angle_rad_at` -> halts at `f=345`).
       - 12 chamfered golden hardened-steel cam sprag rollers that pivot cleanly outward (`C.sprag_unlock_t`)
         to decouple the spinning cyan-gold outer rotor drum (`C.rotor_angle_rad_at`).
       - Smooth 64-segment curved cyan-gold freewheel motion-arc indicators around the outer race.
  2. `3D Botanical Veined Maple Samara` (`Heli_MapleSeed_Root`, Beat 4 `961..1290`):
       - Forced-perspective foreground-left botanical specimen (`~0.46 m` sculpted veined papery wing + curved
         leading-edge woody rib + rounded weighted nutlet) matched visually to the 1:1 Airbus H145 on the right!
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import heli_contract as C
import heli_fuselage as HF
import heli_materials as M


def _key_visibility(objs: list[bpy.types.Object], windows: list[tuple[int, int]], total_frames: int) -> None:
    def _vis(f: int) -> bool:
        return any(a <= f <= b for a, b in windows)

    frames = {1, total_frames}
    for a, b in windows:
        for f in (a - 1, a, b, b + 1):
            if 1 <= f <= total_frames:
                frames.add(f)
    for obj in objs:
        for f in sorted(frames):
            h = not _vis(f)
            obj.hide_render = h
            obj.hide_viewport = h
            obj.keyframe_insert("hide_render", frame=f)
            obj.keyframe_insert("hide_viewport", frame=f)
        ad = obj.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if fc.data_path.startswith("hide_"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def _add_gear_ring(
    bm: bmesh.types.BMesh,
    r_inner: float,
    r_outer: float,
    thickness: float,
    n_teeth: int,
    tooth_h: float,
    mat_idx: int = 0,
    z_off: float = 0.0,
) -> None:
    n_seg = max(24, n_teeth * 2)
    z0, z1 = z_off - 0.5 * thickness, z_off + 0.5 * thickness
    in_b, in_t, out_b, out_t = [], [], [], []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        r_o = r_outer + (tooth_h if (i % 2 == 0 and n_teeth > 0) else 0.0)
        ca, sa = math.cos(a), math.sin(a)
        in_b.append(bm.verts.new((r_inner * ca, r_inner * sa, z0)))
        in_t.append(bm.verts.new((r_inner * ca, r_inner * sa, z1)))
        out_b.append(bm.verts.new((r_o * ca, r_o * sa, z0)))
        out_t.append(bm.verts.new((r_o * ca, r_o * sa, z1)))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        for quad in (
            (in_t[i], out_t[i], out_t[j], in_t[j]),
            (out_b[i], in_b[i], in_b[j], out_b[j]),
            (out_b[i], out_b[j], out_t[j], out_t[i]),
            (in_b[j], in_b[i], in_t[i], in_t[j]),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_idx


def _build_dorsal_sprag_clutch(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> dict[str, Any]:
    """Build true 1:1 12-Sprag Freewheeling Clutch & Seized Turbine Gearbox inside `Heli_Root`."""
    mat_steel = M.make_pbr("Mat_Clutch_HardSteel", (0.58, 0.62, 0.68), metallic=0.92, roughness=0.22)
    mat_gold = M.make_pbr("Mat_Clutch_SpragGold", (0.96, 0.74, 0.22), metallic=0.90, roughness=0.20, emit_rgb=(1.0, 0.72, 0.14), emit_str=0.45)
    mat_dead = M.make_pbr("Mat_Clutch_SeizedRed", (0.88, 0.10, 0.06), metallic=0.72, roughness=0.30, emit_rgb=(1.0, 0.12, 0.05), emit_str=1.25)
    mat_free = M.make_pbr("Mat_Clutch_FreeCyan", (0.12, 0.86, 1.00), metallic=0.65, roughness=0.22, emit_rgb=(0.14, 0.88, 1.00), emit_str=1.35)

    clutch_root = bpy.data.objects.new("H145_SpragClutch_Root", None)
    clutch_root.parent = heli_root
    clutch_root.location = Vector(C.HELI_CLUTCH_LOCAL_POS)
    HF.link_obj(clutch_root, col)

    # 1. Inner Engine-Driven Hub & Seized Horizontal Turbine Shaft (`f=345` hard mechanical lock!)
    eng_hub = bpy.data.objects.new("H145_Clutch_EngineInnerHub", None)
    eng_hub.parent = clutch_root
    HF.link_obj(eng_hub, col)
    bm_in = bmesh.new()
    _add_gear_ring(bm_in, 0.06, 0.185, 0.22, n_teeth=16, tooth_h=0.014, mat_idx=1)
    HF.add_strut(bm_in, Vector((0.0, 0.0, -0.22)), Vector((0.0, 0.0, 0.20)), 0.09, 0.09, mat_idx=0, segs=18)
    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    eng_hub_mesh = HF.new_bmesh_obj("H145_Clutch_InnerMesh", bm_in, [mat_steel, mat_dead], col, parent=eng_hub, smooth=True)

    # Horizontal Turbine Input Pinion Shaft connecting aft starboard turbine (`Y=+0.93` rel to clutch) into main gearbox!
    turb_shaft = bpy.data.objects.new("H145_Clutch_TurbineShaft", None)
    turb_shaft.parent = clutch_root
    turb_shaft.location = Vector((0.28, 0.72, 0.0))
    HF.link_obj(turb_shaft, col)
    bm_ts = bmesh.new()
    HF.add_strut(bm_ts, Vector((0.0, -0.52, 0.0)), Vector((0.0, 0.58, 0.0)), 0.055, 0.055, mat_idx=0, segs=16)
    # Bevel gear wheel & compressor fins turning crimson as engine seizes
    res_c1 = bmesh.ops.create_cone(
        bm_ts, cap_ends=True, cap_tris=False, segments=24,
        radius1=0.16, radius2=0.11, depth=0.10,
        matrix=Matrix.Translation((0.0, -0.44, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
    )
    c1_vs = set(res_c1["verts"])
    for f in bm_ts.faces:
        if all(v in c1_vs for v in f.verts):
            f.material_index = 1
    res_c2 = bmesh.ops.create_cone(
        bm_ts, cap_ends=True, cap_tris=False, segments=20,
        radius1=0.19, radius2=0.19, depth=0.34,
        matrix=Matrix.Translation((0.0, 0.22, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
    )
    c2_vs = set(res_c2["verts"])
    for f in bm_ts.faces:
        if all(v in c2_vs for v in f.verts):
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_ts, faces=bm_ts.faces)
    turb_mesh = HF.new_bmesh_obj("H145_Clutch_TurbineMesh", bm_ts, [mat_steel, mat_dead], col, parent=turb_shaft, smooth=True)

    # 2. Spinning Outer Rotor Drum (`C.rotor_angle_rad_at` — continues spinning freely!)
    outer_drum = bpy.data.objects.new("H145_Clutch_OuterRotorDrum", None)
    outer_drum.parent = clutch_root
    HF.link_obj(outer_drum, col)
    bm_out = bmesh.new()
    _add_gear_ring(bm_out, 0.305, 0.375, 0.21, n_teeth=32, tooth_h=0.018, mat_idx=0)
    # Glowing cyan freewheel upper rim ring
    _add_gear_ring(bm_out, 0.312, 0.368, 0.032, n_teeth=0, tooth_h=0.0, mat_idx=1, z_off=0.125)
    # Smooth 64-segment curved cyan motion-arc ribbons around outer drum
    for a0_deg in (20.0, 140.0, 260.0):
        prev = None
        for k in range(17):
            ang = math.radians(a0_deg + k * 5.0)
            pt = Vector((0.43 * math.cos(ang), 0.43 * math.sin(ang), 0.14))
            if prev is not None:
                HF.add_strut(bm_out, prev, pt, 0.011, 0.011, mat_idx=1, segs=8)
            prev = pt
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    outer_mesh = HF.new_bmesh_obj("H145_Clutch_OuterMesh", bm_out, [mat_steel, mat_free], col, parent=outer_drum, smooth=True)

    # 3. 12 Individual Chamfered Golden Hardened-Steel Cam Sprag Rollers!
    sprag_pivots: list[bpy.types.Object] = []
    sprag_meshes: list[bpy.types.Object] = []
    r_sprag = 0.246
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        piv = bpy.data.objects.new(f"H145_SpragPivot_{i:02d}", None)
        piv.parent = outer_drum
        piv.location = Vector((r_sprag * math.cos(ang), r_sprag * math.sin(ang), 0.02))
        HF.link_obj(piv, col)
        sprag_pivots.append(piv)

        bm_s = bmesh.new()
        # Asymmetric figure-8 cam sprag profile (wedges tightly when engine drives; pivots free when rotor outruns!)
        HF.add_box(bm_s, (0.0, 0.0, 0.0), (0.088, 0.042, 0.175), mat_idx=0, bevel_w=0.012)
        HF.add_box(bm_s, (0.032, 0.012, 0.0), (0.036, 0.024, 0.165), mat_idx=0, bevel_w=0.008)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        sm = HF.new_bmesh_obj(f"H145_Sprag_{i:02d}", bm_s, [mat_gold], col, parent=piv, smooth=True)
        sprag_meshes.append(sm)

    # Keyframe Beat 2 Clutch Kinematics (Engine shaft seizes dead @ f=345; 12 sprags unlock @ f=388..432; outer drum glides!)
    kfs = sorted(set(range(238, 572, 4)) | set(range(330, 445, 2)) | {238, 345, 405, 570})
    for f in kfs:
        ff = float(f)
        eng_a = C.engine_shaft_angle_rad_at(ff)
        rot_a = C.rotor_angle_rad_at(ff) * 0.42  # Readable dramatic mechanical speed in macro X-ray!
        eng_hub.rotation_euler = Euler((0.0, 0.0, eng_a), "XYZ")
        eng_hub.keyframe_insert("rotation_euler", frame=f)
        turb_shaft.rotation_euler = Euler((0.0, eng_a * 2.2, 0.0), "XYZ")
        turb_shaft.keyframe_insert("rotation_euler", frame=f)
        outer_drum.rotation_euler = Euler((0.0, 0.0, rot_a), "XYZ")
        outer_drum.keyframe_insert("rotation_euler", frame=f)

        u_sprag = C.sprag_unlock_t(ff)
        tilt_deg = C.lerp(24.0, -30.0, u_sprag)  # Clearly flips from wedged-locked to freewheeling-open!
        for i, piv in enumerate(sprag_pivots):
            base_a = 2.0 * math.pi * i / 12.0
            piv.rotation_euler = Euler((0.0, 0.0, base_a + math.radians(tilt_deg)), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=f)

    # Visible ONLY during Beat 2 X-ray window (`240..570`) so zero unnecessary geometry renders outside Beat 2!
    clutch_objs = [eng_hub_mesh, turb_mesh, outer_mesh] + sprag_meshes
    _key_visibility(clutch_objs, [(240, 570)], total_frames)
    return {"clutch_root": clutch_root, "objs": clutch_objs}


def _make_maple_wing_mat() -> bpy.types.Material:
    """Translucent veined papery botanical amber maple samara wing shader (sunlit subsurface glow!)."""
    mat = bpy.data.materials.new("Mat_Maple_BotanicalWing")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    fc, ca, cb = C.get_mix_sockets(mix_c)
    ca.default_value = (0.76, 0.50, 0.18, 1.0)  # Golden papery membrane
    cb.default_value = (0.42, 0.24, 0.08, 1.0)  # Darker botanical leaf veins
    nt.links.new(wave.outputs["Fac"], fc)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.52
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.62, 0.18, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.22  # Subtle golden sunset translucency

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_maple_samara(col: bpy.types.Collection, total_frames: int) -> bpy.types.Object:
    """
    Hyper-Detailed Forced-Perspective Botanical 3D Maple Samara (`~0.46 m` wing, Beat 4 `961..1290`).
    Weighted woody nutlet + curved tapered leading-edge spine + delicate veined translucent papery wing!
    """
    mat_nut = M.make_weathered_aircraft_paint(
        "Mat_Maple_WoodyNut", (0.34, 0.19, 0.08), (0.20, 0.10, 0.04),
        rough_lo=0.58, rough_hi=0.78, metallic=0.0, coat=0.05, bump_str=0.09,
    )
    mat_wing = _make_maple_wing_mat()

    maple_root = bpy.data.objects.new("Heli_MapleSeed_Root", None)
    HF.link_obj(maple_root, col)

    bm = bmesh.new()
    # 1. Weighted Sculpted Seed Nutlet at pivot origin (`-0.06 .. +0.06 m`)
    bmesh.ops.create_uvsphere(
        bm, u_segments=20, v_segments=14, radius=1.0,
        matrix=Matrix.Translation((0.0, 0.0, 0.0)) @ Matrix.Diagonal((0.072, 0.052, 0.036, 1.0)),
    )
    for f in bm.faces:
        f.material_index = 0

    # 2. Curved Woody Leading-Edge Rib (`X = +0.04 .. +0.46 m`)
    rib_pts = [
        Vector((0.04, 0.015, 0.006)),
        Vector((0.16, 0.036, 0.010)),
        Vector((0.30, 0.044, 0.008)),
        Vector((0.43, 0.022, 0.003)),
    ]
    for p0, p1, r0, r1 in zip(rib_pts[:-1], rib_pts[1:], (0.014, 0.010, 0.006), (0.010, 0.006, 0.0025)):
        HF.add_strut(bm, p0, p1, r0, r1, mat_idx=0, segs=10)

    # 3. Sculpted Swept Papery Samara Airfoil Membrane with Camber & Thickness (`20` chord ribs!)
    n_u = 18
    top_le, top_te, bot_le, bot_te = [], [], [], []
    for i in range(n_u + 1):
        u = i / float(n_u)
        x = C.lerp(0.04, 0.46, u)
        # Authentic maple samara silhouette: narrow near nutlet, broad rounded outer paddle!
        y_le = 0.015 + 0.032 * math.sin(math.pi * u)
        chord = 0.04 + 0.145 * (math.sin(math.pi * (u ** 0.78)) ** 0.85)
        y_te = y_le - chord
        camber = 0.012 * math.sin(math.pi * u)
        thick = C.lerp(0.007, 0.0025, u)
        top_le.append(bm.verts.new((x, y_le, camber + thick)))
        top_te.append(bm.verts.new((x, y_te, camber * 0.4 + thick * 0.5)))
        bot_le.append(bm.verts.new((x, y_le, camber - thick)))
        bot_te.append(bm.verts.new((x, y_te, camber * 0.4 - thick * 0.5)))
    for i in range(n_u):
        for quad in (
            (top_le[i], top_le[i + 1], top_te[i + 1], top_te[i]),
            (bot_te[i], bot_te[i + 1], bot_le[i + 1], bot_le[i]),
            (top_te[i], top_te[i + 1], bot_te[i + 1], bot_te[i]),
        ):
            f = bm.faces.new(quad)
            f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    maple_mesh = HF.new_bmesh_obj("Heli_MapleSeed_Mesh", bm, [mat_nut, mat_wing], col, parent=maple_root, smooth=True)

    # Keyframe Beat 4 forced-perspective autorotation descent & spin (`961..1290`)
    for f in sorted(set(range(961, 1291, 3)) | {961, 1290}):
        pos, rot = C.maple_seed_pose_at(float(f))
        maple_root.location = Vector(pos)
        maple_root.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
        maple_root.keyframe_insert("location", frame=f)
        maple_root.keyframe_insert("rotation_euler", frame=f)

    _key_visibility([maple_mesh], [(961, 1290)], total_frames)
    return maple_root


def build_mechanisms(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    clutch = _build_dorsal_sprag_clutch(heli_root, col, total_frames)
    maple = _build_maple_samara(col, total_frames)
    return {"clutch": clutch, "maple": maple}
