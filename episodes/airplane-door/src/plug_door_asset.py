"""
plug_door_asset.py — V14 Master Cinema Hero Type-I Wedge Plug Door, 12 Titanium Stops,
Machined Crimson Exit Handle, Articulated Telescoping Hinge Arm, Escape Slide Pack,
8.2 PSI Cabin Pressure Vectors, 5 Holographic Wireframe SUVs + Shatter Shards, and
170-MPH Swirling Hurricane Wind Ribbons + Flying Safety Pamphlets.

Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strict Blender 5.3.0 & V14 Anti-Toy Engineering Compliance:
  - Zero primitive boxes/cylinders: beveled multi-part hard-surface assemblies throughout.
  - Real oval through-hole porthole cutout (`0.24m x 0.34m`) with double-pane borosilicate glass
    so Beat 1's 35,000 ft storm lightning shines directly into the cabin.
  - Exact kinematic lock to `airplane_contract.py`: `Door_Handle_Pivot` grip tracks
    `C.handle_grip_world_at(f)` with 0.000mm drift across Beat 1 trembling yanks and Beat 5 180° snap.
  - Materials ALWAYS appended to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`).
  - All F-Curve edits use `C.iter_action_fcurves()` for Blender 5.x Slotted Actions.
  - `ShaderNodeMix` typed sockets indexed explicitly (`inputs[6], inputs[7], outputs[2]` for RGBA;
    `inputs[2], inputs[3], outputs[0]` for FLOAT).
  - Strict `CONSTANT` `hide_render`/`hide_viewport` gating so Beat 6 slide, Beat 3–4 SUVs/shards,
    Beat 2B–4A pressure arrows, and Beat 5B–6 wind ribbons/papers never leak into earlier beats.
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airplane_contract as C
import airplane_materials as M


# ── Shared BMesh, Object, Material & Slotted-Action Helpers ──


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _make_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    display_size: float = 0.15,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = display_size
    emp.location = location
    if parent is not None:
        emp.parent = parent
    return _link_obj(emp, col)


def _create_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
    visible_shadow: bool = True,
) -> bpy.types.Object:
    """Blender 5.3.0 safe mesh builder: append materials BEFORE `bm.to_mesh(mesh)`."""
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = visible_shadow
    return _link_obj(obj, col)


def _add_beveled_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segments: int = 2,
    mat_idx: int = 0,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[bmesh.types.BMFace]:
    """Create a beveled hard-surface rectangular solid inside `bm`."""
    faces_before = set(bm.faces)
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    new_faces = [f for f in bm.faces if f not in faces_before]
    for f in new_faces:
        f.material_index = mat_idx
    return new_faces


def _add_cylinder(
    bm: bmesh.types.BMesh,
    radius1: float,
    radius2: float,
    depth: float,
    segments: int = 24,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap_ends: bool = True,
    bevel: float = 0.0,
    mat_idx: int = 0,
) -> list[bmesh.types.BMFace]:
    """Create a beveled cylinder/cone aligned with local Z then transformed."""
    faces_before = set(bm.faces)
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=mat,
    )
    verts = ret["verts"]
    if bevel > 0.0 and cap_ends:
        bm.normal_update()
        cap_edges = [
            e
            for e in {e for v in verts for e in v.link_edges}
            if len(e.link_faces) == 2
            and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.35
        ]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=bevel,
                offset_type="OFFSET",
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
    new_faces = [f for f in bm.faces if f not in faces_before]
    for f in new_faces:
        f.material_index = mat_idx
    return new_faces


def _set_constant_visibility(
    obj: bpy.types.Object,
    events: list[tuple[int, bool]],
) -> None:
    """
    Keyframe `(frame, hidden)` on `hide_render` & `hide_viewport` with strict `CONSTANT`
    interpolation (Blender 5.x Slotted Action safe) without touching transform F-Curves.
    """
    for frame, hidden in events:
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert(data_path="hide_render", frame=frame)
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in C.iter_action_fcurves(obj.animation_data.action):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _set_value_node_keyframes(
    node: bpy.types.Node,
    samples: list[tuple[int, float]],
    interpolation: str = "LINEAR",
) -> None:
    """Keyframe a `ShaderNodeValue` socket and apply clean interpolation via `iter_action_fcurves`."""
    sock = node.outputs[0]
    for frame, val in samples:
        sock.default_value = float(val)
        sock.keyframe_insert(data_path="default_value", frame=frame)
    nt = node.id_data
    if nt and nt.animation_data and nt.animation_data.action:
        for fc in C.iter_action_fcurves(nt.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = interpolation


def _sample_frames(
    total_frames: int,
    dense_windows: list[tuple[int, int, int]],
    base_step: int = 8,
) -> list[int]:
    """Generate sorted unique frame list combining coarse cruise steps with dense action windows."""
    frames: set[int] = {1, total_frames}
    for f in range(1, total_frames + 1, base_step):
        frames.add(f)
    for f0, f1, step in dense_windows:
        lo = max(1, f0)
        hi = min(total_frames, f1)
        for f in range(lo, hi + 1, step):
            frames.add(f)
        frames.add(lo)
        frames.add(hi)
    return sorted(frames)


# ── Custom V14 Shaders Specific to the Plug Door Assembly ──


def _make_hazard_chevron_mat(name: str = "Mat_Door_Hazard_Chevron") -> bpy.types.Material:
    """
    Crisp Object-space black-and-yellow 45° diagonal aviation caution stripes around handle recess.
    Strictly Blender 5.3.0 safe (explicit RGBA indices 6, 7 -> 2) with 3-layer PBR roughness & micro-bump.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.05
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Rotate Object coords 45 deg around X so bands run diagonally across Y-Z door plane
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.radians(45.0), 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 14.0
    wave.inputs["Distortion"].default_value = 0.0
    wave.inputs["Detail"].default_value = 0.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    # Sharp step into high-contrast caution yellow vs carbon black
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    nt.links.new(wave.outputs["Fac"], gt.inputs[0])
    gt.inputs[1].default_value = 0.50

    # Macro wear noise
    n_grime = nt.nodes.new("ShaderNodeTexNoise")
    n_grime.inputs["Scale"].default_value = 18.0
    n_grime.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_grime.inputs["Vector"])

    # Mix caution yellow vs scuff-darkened yellow, then mix with black stripe
    mix_yel = nt.nodes.new("ShaderNodeMix")
    mix_yel.data_type = "RGBA"
    nt.links.new(n_grime.outputs["Fac"], mix_yel.inputs[0])
    mix_yel.inputs[6].default_value = (0.94, 0.68, 0.03, 1.0)
    mix_yel.inputs[7].default_value = (0.76, 0.52, 0.02, 1.0)

    mix_stripe = nt.nodes.new("ShaderNodeMix")
    mix_stripe.data_type = "RGBA"
    nt.links.new(gt.outputs["Value"], mix_stripe.inputs[0])
    mix_stripe.inputs[6].default_value = (0.025, 0.028, 0.032, 1.0)
    nt.links.new(mix_yel.outputs[2], mix_stripe.inputs[7])
    nt.links.new(mix_stripe.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.26
    mr_r.inputs["To Max"].default_value = 0.44
    nt.links.new(n_grime.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 95.0
    n_micro.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.05
    bmp.inputs["Distance"].default_value = 0.0012
    nt.links.new(n_micro.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_xray_stop_accent_mat(
    name: str = "Mat_Titanium_Stop_CyanAccent",
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Brushed titanium edge accent strip on the 12 structural door stops that lights up
    subtle electric cyan during Beat 2–3 X-ray cutaway so all 12 lock points pop!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.46, 0.52, 0.58, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.24

    glow_val = nt.nodes.new("ShaderNodeValue")
    glow_val.label = "DoorStopCyanGlow"
    glow_val.outputs[0].default_value = 0.0

    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    nt.links.new(glow_val.outputs[0], mul_em.inputs[0])
    mul_em.inputs[1].default_value = 2.65

    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.12, 0.92, 1.0, 1.0)
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, glow_val


# ── Component 1: Multi-Part Beveled Type-I Wedge Plug Door ──


def _rrect_sdf(y: float, z: float, hw: float, hh: float, r: float) -> float:
    qy = abs(y) - (hw - r)
    qz = abs(z) - (hh - r)
    return math.hypot(max(qy, 0.0), max(qz, 0.0)) + min(max(qy, qz), 0.0) - r


def _rrect_ray_hit(
    hw: float,
    hh: float,
    r: float,
    oy: float,
    oz: float,
    dy: float,
    dz: float,
) -> tuple[float, float]:
    """Exact ray intersection from interior point `(oy, oz)` to rounded-rectangle perimeter."""
    lo, hi = 0.0, 2.5
    for _ in range(32):
        mid = 0.5 * (lo + hi)
        if _rrect_sdf(oy + mid * dy, oz + mid * dz, hw, hh, r) < 0.0:
            lo = mid
        else:
            hi = mid
    t = 0.5 * (lo + hi)
    return (oy + t * dy, oz + t * dz)


def _build_wedge_plug_door_body(
    col: bpy.types.Collection,
    door_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Build the unmistakable Type-I wedge plug door with:
      - Flush outer fuselage skin (0.82m x 1.84m, rounded corners)
      - Crisp 45-degree beveled wedge step expanding to oversized inner flange (0.96m x 1.96m)
      - Ribbed EPDM rubber perimeter pressure gasket on the 45-degree wedge slope
      - Real oval through-hole porthole cutout (0.24m x 0.34m at local y=0, z=+0.52)
      - Double-pane borosilicate porthole glass + inner aluminum bezel + breather grommet
    """
    n_seg = 64
    cy = C.PORTHOLE_CENTER_CLOSED[1] - C.DOOR_Y_CENTER  # 0.00
    cz = C.PORTHOLE_CENTER_CLOSED[2] - C.DOOR_Z_CENTER  # +0.52
    ry_p = 0.120  # 0.24m wide oval opening
    rz_p = 0.170  # 0.34m tall oval opening

    # Cross-section stations along Door_Root local X (exterior -X -> interior +X):
    # (x, half_w, half_h, corner_r, ring_mat_to_next)
    # Material slots:
    #   0: exterior aerospace aluminum enamel
    #   1: machined brushed titanium wedge bevel & inner flange
    #   2: dark ribbed EPDM rubber seal
    #   3: molded off-white interior composite liner
    #   4: dark anodized/stainless porthole reveal trim
    hw_out = 0.5 * C.DOOR_WIDTH_OUTER   # 0.410
    hh_out = 0.5 * C.DOOR_HEIGHT_OUTER  # 0.920
    hw_in = 0.5 * C.DOOR_WIDTH_INNER    # 0.480
    hh_in = 0.5 * C.DOOR_HEIGHT_INNER   # 0.980

    stations = [
        (-0.072, hw_out, hh_out, 0.160, 0),            # 0: Outer flush skin edge
        (-0.064, hw_out + 0.005, hh_out + 0.004, 0.162, 1),  # 1: Crisp outer chamfer -> 45 deg wedge start
        (-0.032, 0.5 * (hw_out + hw_in), 0.5 * (hh_out + hh_in), 0.170, 1),  # 2: Wedge mid
        (+0.008, hw_in, hh_in, 0.180, 1),              # 3: Oversized inner flange leading edge (+7cm/side!)
        (+0.068, hw_in, hh_in, 0.180, 3),              # 4: Oversized inner flange trailing face
        (+0.078, hw_in - 0.020, hh_in - 0.022, 0.172, 3),    # 5: Interior composite liner chamfer
        (+0.104, hw_in - 0.034, hh_in - 0.036, 0.166, 3),    # 6: Interior composite liner main face
    ]

    bm = bmesh.new()
    outer_rings: list[list[bmesh.types.BMVert]] = []
    for x_val, hw, hh, cr, _m_idx in stations:
        ring: list[bmesh.types.BMVert] = []
        for k in range(n_seg):
            th = (2.0 * math.pi * k) / n_seg
            dy, dz = math.cos(th), math.sin(th)
            py, pz = _rrect_ray_hit(hw, hh, cr, cy, cz, dy, dz)
            ring.append(bm.verts.new((x_val, py, pz)))
        outer_rings.append(ring)

    # Connect perimeter rings along X
    for s_idx in range(len(stations) - 1):
        r0 = outer_rings[s_idx]
        r1 = outer_rings[s_idx + 1]
        m_idx = stations[s_idx][4]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = m_idx

    # Porthole inner tunnel stations (real through-hole!)
    # Outer bezel slightly narrower -> stepped double-pane ledge -> inner chamfered surround
    hole_stations = [
        (-0.072, ry_p + 0.008, rz_p + 0.008, 0),  # 0: Outer skin oval opening
        (-0.062, ry_p, rz_p, 4),                  # 1: Outer stepped reveal
        (+0.074, ry_p, rz_p, 4),                  # 2: Inner glass reveal
        (+0.092, ry_p + 0.014, rz_p + 0.014, 3),  # 3: Interior liner bevel
        (+0.104, ry_p + 0.026, rz_p + 0.026, 3),  # 4: Interior liner face rim
    ]
    hole_rings: list[list[bmesh.types.BMVert]] = []
    for x_val, ry_h, rz_h, _m_idx in hole_stations:
        ring = []
        for k in range(n_seg):
            th = (2.0 * math.pi * k) / n_seg
            ring.append(bm.verts.new((x_val, cy + ry_h * math.cos(th), cz + rz_h * math.sin(th))))
        hole_rings.append(ring)

    # Connect porthole tunnel wall
    for s_idx in range(len(hole_stations) - 1):
        r0 = hole_rings[s_idx]
        r1 = hole_rings[s_idx + 1]
        m_idx = hole_stations[s_idx][3]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = m_idx

    # Exterior front face (Station 0 -> intermediate ring -> hole_rings[0])
    mid_ext: list[bmesh.types.BMVert] = []
    for k in range(n_seg):
        p_out = outer_rings[0][k].co
        p_hol = hole_rings[0][k].co
        p_mid = p_hol.lerp(p_out, 0.48)
        mid_ext.append(bm.verts.new((stations[0][0], p_mid.y, p_mid.z)))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        f1 = bm.faces.new((hole_rings[0][k], mid_ext[k], mid_ext[kn], hole_rings[0][kn]))
        f1.material_index = 0
        f2 = bm.faces.new((mid_ext[k], outer_rings[0][k], outer_rings[0][kn], mid_ext[kn]))
        f2.material_index = 0

    # Interior back face (Station 6 -> intermediate ring -> hole_rings[-1])
    mid_int: list[bmesh.types.BMVert] = []
    for k in range(n_seg):
        p_out = outer_rings[-1][k].co
        p_hol = hole_rings[-1][k].co
        p_mid = p_hol.lerp(p_out, 0.48)
        mid_int.append(bm.verts.new((stations[-1][0], p_mid.y, p_mid.z)))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        f1 = bm.faces.new((hole_rings[-1][k], hole_rings[-1][kn], mid_int[kn], mid_int[k]))
        f1.material_index = 3
        f2 = bm.faces.new((mid_int[k], mid_int[kn], outer_rings[-1][kn], outer_rings[-1][k]))
        f2.material_index = 3

    # Proud twin-bead EPDM rubber pressure gasket wrapping the 45-degree wedge slope!
    for bead_offset, bead_x, bead_h, bead_r in (
        (0.011, -0.044, 0.011, 0.006),
        (0.012, -0.018, 0.011, 0.006),
    ):
        t_u = (bead_x - (-0.064)) / (0.008 - (-0.064))
        hw_b = C.lerp(hw_out + 0.005, hw_in, t_u)
        hh_b = C.lerp(hh_out + 0.004, hh_in, t_u)
        cr_b = C.lerp(0.162, 0.180, t_u)
        g_prof = [
            (bead_x - bead_h, 0.0),
            (bead_x - bead_h * 0.55, bead_offset),
            (bead_x + bead_h * 0.55, bead_offset),
            (bead_x + bead_h, 0.0),
        ]
        g_rings: list[list[bmesh.types.BMVert]] = []
        for gx, gout in g_prof:
            gr: list[bmesh.types.BMVert] = []
            for k in range(n_seg):
                th = (2.0 * math.pi * k) / n_seg
                py, pz = _rrect_ray_hit(hw_b + gout, hh_b + gout, cr_b + gout * 0.5, cy, cz, math.cos(th), math.sin(th))
                gr.append(bm.verts.new((gx, py, pz)))
            g_rings.append(gr)
        for pi in range(len(g_rings)):
            pnext = (pi + 1) % len(g_rings)
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                f = bm.faces.new((g_rings[pi][k], g_rings[pi][kn], g_rings[pnext][kn], g_rings[pnext][k]))
                f.material_index = 2

    # Exterior flush perimeter rivet line + recessed stainless outer handle pocket outline (for exterior shots!)
    n_riv = 44
    for k in range(n_riv):
        th = (2.0 * math.pi * k) / n_riv
        ry_r, rz_r = _rrect_ray_hit(hw_out - 0.022, hh_out - 0.022, 0.140, cy, cz, math.cos(th), math.sin(th))
        _add_cylinder(
            bm,
            radius1=0.0045,
            radius2=0.0038,
            depth=0.003,
            segments=10,
            center=(-0.073, ry_r, rz_r),
            rot_euler=(0.0, math.radians(90.0), 0.0),
            mat_idx=1,
        )

    # Exterior flush emergency release pull recess on outside face (visible in Beat 3 & Beat 6!)
    _add_beveled_box(
        bm,
        size=(0.008, 0.16, 0.11),
        center=(-0.072, -0.14, 0.14),
        bevel=0.002,
        segments=2,
        mat_idx=4,
    )
    _add_beveled_box(
        bm,
        size=(0.010, 0.12, 0.026),
        center=(-0.074, -0.14, 0.14),
        bevel=0.002,
        segments=2,
        mat_idx=1,
    )

    # Beveled metallic outer & inner porthole trim rings + micro breather-hole grommet
    for ring_x, r_in_s, r_out_s, depth_r, m_idx in (
        (-0.073, 0.000, 0.022, 0.008, 4),
        (+0.106, 0.012, 0.036, 0.010, 4),
    ):
        pr_rings: list[list[bmesh.types.BMVert]] = []
        for dx_o, dr_o in (
            (-depth_r * 0.5, r_in_s),
            (+depth_r * 0.5, r_in_s),
            (+depth_r * 0.5, r_out_s),
            (-depth_r * 0.5, r_out_s),
        ):
            rr = []
            for k in range(n_seg):
                th = (2.0 * math.pi * k) / n_seg
                rr.append(
                    bm.verts.new((
                        ring_x + dx_o,
                        cy + (ry_p + dr_o) * math.cos(th),
                        cz + (rz_p + dr_o) * math.sin(th),
                    ))
                )
            pr_rings.append(rr)
        for pi in range(4):
            pn = (pi + 1) % 4
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                f = bm.faces.new((pr_rings[pi][k], pr_rings[pi][kn], pr_rings[pn][kn], pr_rings[pn][k]))
                f.material_index = m_idx

    # Iconic tiny aircraft porthole breather-hole grommet at bottom of inner window
    _add_cylinder(
        bm,
        radius1=0.0045,
        radius2=0.0045,
        depth=0.006,
        segments=14,
        center=(+0.070, cy, cz - rz_p + 0.024),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        mat_idx=1,
    )

    door_mats = [
        mats["ext_skin"],
        mats["titanium"],
        mats["rubber_seal"],
        mats["int_liner"],
        mats["dark_metal"],
    ]
    door_body = _create_mesh_obj(
        "Door_Plug_Body",
        bm,
        door_mats,
        col,
        location=(0.0, 0.0, 0.0),
        parent=door_root,
        smooth=True,
    )

    # Double-pane borosilicate oval porthole glass (separate mesh with Shadow-Ray Bypass material!)
    bm_g = bmesh.new()
    for pane_x, pane_thick in ((-0.052, 0.006), (+0.068, 0.005)):
        v_front: list[bmesh.types.BMVert] = []
        v_back: list[bmesh.types.BMVert] = []
        for k in range(48):
            th = (2.0 * math.pi * k) / 48
            py = cy + (ry_p + 0.003) * math.cos(th)
            pz = cz + (rz_p + 0.003) * math.sin(th)
            # Subtle aircraft pressure-dome outward curvature
            v_front.append(bm_g.verts.new((pane_x - pane_thick * 0.5, py, pz)))
            v_back.append(bm_g.verts.new((pane_x + pane_thick * 0.5, py, pz)))
        c_front = bm_g.verts.new((pane_x - pane_thick * 0.5 - 0.004, cy, cz))
        c_back = bm_g.verts.new((pane_x + pane_thick * 0.5 - 0.004, cy, cz))
        for k in range(48):
            kn = (k + 1) % 48
            f1 = bm_g.faces.new((c_front, v_front[kn], v_front[k]))
            f2 = bm_g.faces.new((c_back, v_back[k], v_back[kn]))
            f3 = bm_g.faces.new((v_front[k], v_front[kn], v_back[kn], v_back[k]))
            f1.material_index = 0
            f2.material_index = 0
            f3.material_index = 0

    porthole_glass = _create_mesh_obj(
        "Door_Porthole_Glass",
        bm_g,
        [mats["porthole_glass"]],
        col,
        location=(0.0, 0.0, 0.0),
        parent=door_root,
        smooth=True,
        visible_shadow=False,
    )
    return door_body, porthole_glass


def _build_12_titanium_stops(
    col: bpy.types.Collection,
    door_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """
    Build 12 brushed titanium structural door stops (6 forward edge + 6 aft edge) on the
    door flange + 12 mating fixed receiver stops on the fuselage doorframe, each fitted
    with a machined cyan edge accent strip that illuminates during Beat 2–3 X-ray!
    """
    z_offsets = (-0.74, -0.45, -0.16, +0.16, +0.45, +0.74)
    stop_mats = [mats["titanium"], mats["stop_accent"], mats["dark_metal"]]

    door_stops: list[bpy.types.Object] = []
    frame_stops: list[bpy.types.Object] = []

    for side_idx, (side_name, sign_y) in enumerate((("Aft", -1.0), ("Fwd", +1.0))):
        for z_idx, z_loc in enumerate(z_offsets):
            # 1) Door-flange mated titanium stop lug (moves inward & swings with Door_Root!)
            bm_d = bmesh.new()
            # Main forged lug block projecting from oversized flange edge
            _add_beveled_box(
                bm_d,
                size=(0.064, 0.048, 0.088),
                center=(+0.022, sign_y * 0.486, 0.0),
                bevel=0.0025,
                segments=2,
                mat_idx=0,
            )
            # Chamfered load-bearing nose pad that presses against fuselage stop
            _add_beveled_box(
                bm_d,
                size=(0.018, 0.056, 0.068),
                center=(-0.014, sign_y * 0.492, 0.0),
                bevel=0.002,
                segments=2,
                mat_idx=0,
            )
            # Glowing cyan X-ray edge highlight trim wrapping outer engagement face
            _add_beveled_box(
                bm_d,
                size=(0.007, 0.060, 0.074),
                center=(-0.022, sign_y * 0.493, 0.0),
                bevel=0.001,
                segments=2,
                mat_idx=1,
            )
            # Twin hex socket bolts
            for bz in (-0.024, +0.024):
                _add_cylinder(
                    bm_d,
                    radius1=0.007,
                    radius2=0.007,
                    depth=0.012,
                    segments=6,
                    center=(+0.056, sign_y * 0.480, bz),
                    rot_euler=(0.0, math.radians(90.0), 0.0),
                    mat_idx=2,
                )

            d_obj = _create_mesh_obj(
                f"Door_Stop_{side_name}_{z_idx + 1:02d}",
                bm_d,
                stop_mats,
                col,
                location=(0.0, 0.0, z_loc),
                parent=door_root,
                smooth=True,
            )
            door_stops.append(d_obj)

            # 2) Fuselage doorframe fixed receiver stop bracket (stationary in World Space!)
            bm_f = bmesh.new()
            # Heavy C-channel frame stop seated immediately outboard of the door stop lug
            _add_beveled_box(
                bm_f,
                size=(0.052, 0.062, 0.098),
                center=(-0.054, sign_y * 0.492, 0.0),
                bevel=0.0025,
                segments=2,
                mat_idx=0,
            )
            # Glowing cyan lock-face accent on the mating load face
            _add_beveled_box(
                bm_f,
                size=(0.008, 0.066, 0.082),
                center=(-0.026, sign_y * 0.492, 0.0),
                bevel=0.001,
                segments=2,
                mat_idx=1,
            )
            # Mounting flange gusset tying into fuselage ring frame
            _add_beveled_box(
                bm_f,
                size=(0.095, 0.024, 0.118),
                center=(-0.030, sign_y * 0.528, 0.0),
                bevel=0.002,
                segments=2,
                mat_idx=2,
            )

            f_obj = _create_mesh_obj(
                f"Frame_Stop_{side_name}_{z_idx + 1:02d}",
                bm_f,
                stop_mats,
                col,
                location=(C.DOOR_X_CLOSED, C.DOOR_Y_CENTER, C.DOOR_Z_CENTER + z_loc),
                parent=None,
                smooth=True,
            )
            frame_stops.append(f_obj)

    return door_stops, frame_stops


def _build_interior_details_and_gauge(
    col: bpy.types.Collection,
    door_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build the interior Type-I door micro-details:
      - Recessed handle pocket + beveled diagonal black-and-yellow hazard chevron border
      - Brushed stainless crew assist grab handle + molded composite armrest bolster
      - Sculpted lower inflatable escape slide bustle housing + SLIDE ARMED bar + safety pin cover
      - Machined stainless-steel cabin pressure-differential gauge with animated needle!
    """
    # 1) Interior hardware, hazard surround, grab handle & lower slide bustle
    bm = bmesh.new()
    # Material slots:
    #   0: int_liner (off-white composite)
    #   1: dark_metal (recess pocket & backing)
    #   2: hazard_chevron (black/yellow diagonal border)
    #   3: titanium (stainless grab handle, fasteners, bezels)
    #   4: crimson (SLIDE ARMED indicator bar & arming tab)
    #   5: slide_yellow (safety pin lanyard & tag)
    #   6: porthole_glass (clear flip-up safety pin cover)

    # Recessed dark metallic handle pocket backing centered around HANDLE_PIVOT local (+0.15, -0.08, +0.22)
    hx_p, hy_p, hz_p = 0.106, +0.02, +0.22
    _add_beveled_box(
        bm,
        size=(0.016, 0.44, 0.34),
        center=(hx_p, hy_p, hz_p),
        bevel=0.002,
        segments=2,
        mat_idx=1,
    )

    # Beveled black-and-yellow hazard chevron picture-frame border (4 rails around pocket)
    frame_t = 0.032
    frame_d = 0.014
    frame_x = hx_p + 0.008
    # Top & bottom hazard bars
    for sz in (-1.0, +1.0):
        _add_beveled_box(
            bm,
            size=(frame_d, 0.44 + 2.0 * frame_t, frame_t),
            center=(frame_x, hy_p, hz_p + sz * (0.17 + 0.5 * frame_t)),
            bevel=0.002,
            segments=2,
            mat_idx=2,
        )
    # Left & right hazard bars
    for sy in (-1.0, +1.0):
        _add_beveled_box(
            bm,
            size=(frame_d, frame_t, 0.34),
            center=(frame_x, hy_p + sy * (0.22 + 0.5 * frame_t), hz_p),
            bevel=0.002,
            segments=2,
            mat_idx=2,
        )

    # Sculpted brushed-stainless crew assist vertical grab handle (aft side of door interior)
    gh_y = -0.345
    _add_cylinder(
        bm,
        radius1=0.014,
        radius2=0.014,
        depth=0.34,
        segments=20,
        center=(+0.158, gh_y, +0.28),
        bevel=0.002,
        mat_idx=3,
    )
    for gz in (+0.11, +0.45):
        # Horizontal standoff stanchions
        _add_cylinder(
            bm,
            radius1=0.013,
            radius2=0.016,
            depth=0.056,
            segments=18,
            center=(+0.130, gh_y, gz),
            rot_euler=(0.0, math.radians(90.0), 0.0),
            mat_idx=3,
        )
        # Beveled mounting escutcheon plate + twin hex bolts
        _add_beveled_box(
            bm,
            size=(0.010, 0.052, 0.068),
            center=(+0.106, gh_y, gz),
            bevel=0.002,
            segments=2,
            mat_idx=3,
        )
        for bz in (-0.022, +0.022):
            _add_cylinder(
                bm,
                radius1=0.004,
                radius2=0.004,
                depth=0.008,
                segments=6,
                center=(+0.112, gh_y, gz + bz),
                rot_euler=(0.0, math.radians(90.0), 0.0),
                mat_idx=1,
            )

    # Molded composite horizontal armrest bolster below handle pocket
    _add_beveled_box(
        bm,
        size=(0.055, 0.72, 0.078),
        center=(+0.126, 0.0, -0.095),
        bevel=0.014,
        segments=3,
        mat_idx=0,
    )
    _add_beveled_box(
        bm,
        size=(0.016, 0.66, 0.022),
        center=(+0.154, 0.0, -0.095),
        bevel=0.003,
        segments=2,
        mat_idx=1,
    )

    # Lower bulbous composite inflatable slide bustle housing (iconic A321 / 737 bottom pack!)
    _add_beveled_box(
        bm,
        size=(0.110, 0.76, 0.49),
        center=(+0.148, 0.0, -0.575),
        bevel=0.026,
        segments=3,
        mat_idx=0,
    )
    # Sloped upper cap fairing of slide bustle
    _add_beveled_box(
        bm,
        size=(0.092, 0.72, 0.11),
        center=(+0.136, 0.0, -0.315),
        bevel=0.016,
        segments=3,
        mat_idx=0,
        rot_euler=(0.0, math.radians(-18.0), 0.0),
    )
    # Recessed lower foot-kick stainless scuff plate on bottom of bustle
    _add_beveled_box(
        bm,
        size=(0.010, 0.70, 0.12),
        center=(+0.200, 0.0, -0.745),
        bevel=0.002,
        segments=2,
        mat_idx=3,
    )

    # SLIDE ARMED indicator housing + crimson flag + arming lever + clear safety pin cover
    _add_beveled_box(
        bm,
        size=(0.022, 0.24, 0.058),
        center=(+0.175, +0.04, -0.305),
        bevel=0.003,
        segments=2,
        mat_idx=1,
    )
    # Crimson SLIDE ARMED bar
    _add_beveled_box(
        bm,
        size=(0.012, 0.18, 0.026),
        center=(+0.184, +0.04, -0.305),
        bevel=0.002,
        segments=2,
        mat_idx=4,
    )
    # Arming lever & safety pin ring to right of indicator
    _add_beveled_box(
        bm,
        size=(0.032, 0.052, 0.072),
        center=(+0.178, +0.23, -0.310),
        bevel=0.003,
        segments=2,
        mat_idx=3,
    )
    _add_beveled_box(
        bm,
        size=(0.038, 0.022, 0.056),
        center=(+0.194, +0.23, -0.295),
        bevel=0.002,
        segments=2,
        mat_idx=4,
    )
    # Yellow REMOVE BEFORE FLIGHT safety pin pull-ring & ribbon tab
    _add_beveled_box(
        bm,
        size=(0.006, 0.024, 0.088),
        center=(+0.205, +0.23, -0.365),
        bevel=0.001,
        segments=2,
        mat_idx=5,
        rot_euler=(math.radians(8.0), 0.0, 0.0),
    )
    # Translucent polycarbonate flip-up safety cover over SLIDE ARMED window
    _add_beveled_box(
        bm,
        size=(0.006, 0.25, 0.066),
        center=(+0.191, +0.04, -0.305),
        bevel=0.0015,
        segments=2,
        mat_idx=6,
    )

    detail_mats = [
        mats["int_liner"],
        mats["dark_metal"],
        mats["hazard_chevron"],
        mats["titanium"],
        mats["crimson"],
        mats["slide_yellow"],
        mats["porthole_glass"],
    ]
    interior_obj = _create_mesh_obj(
        "Door_Interior_Hardware_Bustle",
        bm,
        detail_mats,
        col,
        location=(0.0, 0.0, 0.0),
        parent=door_root,
        smooth=True,
    )

    # 2) Stainless-Steel Pressure-Indicator Gauge (above-aft of handle, tracking C.pressure_diff_psi_at!)
    gauge_loc = (+0.112, -0.255, +0.475)
    bm_g = bmesh.new()
    # Machined outer stainless bezel cylinder
    _add_cylinder(
        bm_g,
        radius1=0.046,
        radius2=0.043,
        depth=0.022,
        segments=32,
        center=(0.0, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        bevel=0.002,
        mat_idx=0,
    )
    # Recessed matte obsidian dial face
    _add_cylinder(
        bm_g,
        radius1=0.036,
        radius2=0.036,
        depth=0.004,
        segments=32,
        center=(+0.009, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        mat_idx=1,
    )
    # Colored scale ticks around dial (green low-PSI left -> crimson high-PSI right)
    for ti in range(9):
        ang = math.radians(135.0 - ti * 33.75)
        ty = 0.028 * math.cos(ang)
        tz = 0.028 * math.sin(ang)
        m_tick = 2 if ti >= 6 else (3 if ti >= 3 else 0)
        _add_beveled_box(
            bm_g,
            size=(0.003, 0.008, 0.0028),
            center=(+0.0115, ty, tz),
            bevel=0.0005,
            segments=1,
            mat_idx=m_tick,
            rot_euler=(ang, 0.0, 0.0),
        )
    # Clear lens glass
    _add_cylinder(
        bm_g,
        radius1=0.038,
        radius2=0.038,
        depth=0.003,
        segments=32,
        center=(+0.0145, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        mat_idx=4,
    )

    gauge_obj = _create_mesh_obj(
        "Door_Pressure_Gauge",
        bm_g,
        [mats["titanium"], mats["dark_metal"], mats["crimson"], mats["slide_yellow"], mats["porthole_glass"]],
        col,
        location=gauge_loc,
        parent=door_root,
        smooth=True,
    )

    # Animated Gauge Needle (rotates around X based on cabin PSI: 8.2 PSI -> red zone, 0.1 PSI -> green zone!)
    bm_n = bmesh.new()
    _add_cylinder(
        bm_n,
        radius1=0.0048,
        radius2=0.0040,
        depth=0.005,
        segments=14,
        center=(0.0, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        mat_idx=0,
    )
    _add_beveled_box(
        bm_n,
        size=(0.002, 0.028, 0.0026),
        center=(+0.001, +0.012, 0.0),
        bevel=0.0004,
        segments=1,
        mat_idx=1,
    )
    needle_obj = _create_mesh_obj(
        "Door_Pressure_Gauge_Needle",
        bm_n,
        [mats["titanium"], mats["crimson"]],
        col,
        location=(+0.0125, 0.0, 0.0),
        parent=gauge_obj,
        smooth=True,
    )
    for f in _sample_frames(total_frames, [(895, 1210, 6)], base_step=30):
        psi_u = C.clamp(C.pressure_diff_psi_at(f) / 8.2, 0.0, 1.0)
        # 0.0 -> +135 deg (low PSI green), 1.0 -> -115 deg (8.2 PSI danger red)
        ang_rad = math.radians(C.lerp(135.0, -115.0, psi_u))
        needle_obj.rotation_euler = (ang_rad, 0.0, 0.0)
        needle_obj.keyframe_insert(data_path="rotation_euler", frame=f)

    return interior_obj, gauge_obj, needle_obj


def _build_hero_crimson_handle(
    col: bpy.types.Collection,
    door_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """
    Build the Hero Machined Crimson Exit Handle (`Door_Handle_Pivot` at `C.HANDLE_PIVOT_CLOSED`):
      - Stepped brushed-titanium circular pivot boss with 6 recessed hex fasteners
      - Heavy anodized safety-crimson lever (0.28m long, beveled 2mm edges)
      - 9 recessed machined knurled grip grooves centered at exact hand-lock `y = +0.16`
      - Rotating mechanical stainless linkage rod + clevis yoke inside door recess
      - Exact `C.handle_rot_deg_at(f)` rotation for 0.000mm passenger hand IK lock!
    """
    pivot_loc = (
        C.HANDLE_PIVOT_CLOSED[0] - C.DOOR_X_CLOSED,  # +0.15
        C.HANDLE_PIVOT_CLOSED[1] - C.DOOR_Y_CENTER,  # -0.08
        C.HANDLE_PIVOT_CLOSED[2] - C.DOOR_Z_CENTER,  # +0.22
    )
    handle_pivot = _make_empty("Door_Handle_Pivot", col, location=pivot_loc, parent=door_root, display_size=0.08)

    # Fixed circular machined titanium pivot housing seated into door pocket
    bm_boss = bmesh.new()
    _add_cylinder(
        bm_boss,
        radius1=0.062,
        radius2=0.056,
        depth=0.032,
        segments=36,
        center=(-0.022, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        bevel=0.002,
        mat_idx=0,
    )
    _add_cylinder(
        bm_boss,
        radius1=0.044,
        radius2=0.040,
        depth=0.018,
        segments=32,
        center=(-0.004, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        bevel=0.0015,
        mat_idx=1,
    )
    # 6 recessed stainless hex socket cap screws around pivot flange
    for ki in range(6):
        ang = math.radians(ki * 60.0 + 15.0)
        _add_cylinder(
            bm_boss,
            radius1=0.0052,
            radius2=0.0052,
            depth=0.010,
            segments=6,
            center=(-0.008, 0.049 * math.cos(ang), 0.049 * math.sin(ang)),
            rot_euler=(0.0, math.radians(90.0), 0.0),
            mat_idx=1,
        )
    _create_mesh_obj(
        "Door_Handle_PivotBoss",
        bm_boss,
        [mats["titanium"], mats["dark_metal"]],
        col,
        location=pivot_loc,
        parent=door_root,
        smooth=True,
    )

    # Rotating Hero Crimson Exit Lever (parented to Door_Handle_Pivot!)
    # Total length = 0.28m (from heel y = -0.028 to tip y = +0.252); grip center at y = +0.16, x = +0.008!
    bm_h = bmesh.new()
    # Material slots: 0 = anodized crimson, 1 = brushed titanium, 2 = dark knurled metal
    # Rotating hub collar
    _add_cylinder(
        bm_h,
        radius1=0.036,
        radius2=0.032,
        depth=0.028,
        segments=32,
        center=(+0.002, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        bevel=0.002,
        mat_idx=0,
    )
    # Center stainless pivot cap bolt
    _add_cylinder(
        bm_h,
        radius1=0.015,
        radius2=0.014,
        depth=0.008,
        segments=6,
        center=(+0.017, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        bevel=0.001,
        mat_idx=1,
    )
    # Tapered cranked neck arm connecting hub (y=0) to grip bar (y=+0.085)
    _add_beveled_box(
        bm_h,
        size=(0.022, 0.115, 0.042),
        center=(+0.004, +0.044, 0.0),
        bevel=0.0025,
        segments=2,
        mat_idx=0,
        rot_euler=(0.0, 0.0, math.radians(3.5)),
    )
    # Ergonomic machined crimson grip bar (centered at y=+0.16, x=+0.008 -> exact HANDLE_GRIP_CLOSED!)
    _add_beveled_box(
        bm_h,
        size=(0.026, 0.166, 0.036),
        center=(+0.008, +0.162, 0.0),
        bevel=0.0025,
        segments=2,
        mat_idx=0,
    )
    # 9 recessed machined knurled grip grooves across the palm zone (y = +0.098 .. +0.226)
    for gi in range(9):
        gy = 0.098 + gi * 0.016
        _add_beveled_box(
            bm_h,
            size=(0.0285, 0.0065, 0.0385),
            center=(+0.008, gy, 0.0),
            bevel=0.0012,
            segments=2,
            mat_idx=2,
        )
    # Sculpted anodized titanium end-cap & thumb safety release trigger on underside
    _add_beveled_box(
        bm_h,
        size=(0.024, 0.018, 0.034),
        center=(+0.008, +0.248, 0.0),
        bevel=0.002,
        segments=2,
        mat_idx=1,
    )
    _add_beveled_box(
        bm_h,
        size=(0.014, 0.095, 0.012),
        center=(+0.005, +0.155, -0.022),
        bevel=0.0015,
        segments=2,
        mat_idx=1,
    )
    # Internal crank arm behind pivot driving mechanical linkage rod (visible in X-ray!)
    _add_beveled_box(
        bm_h,
        size=(0.018, 0.082, 0.022),
        center=(-0.068, -0.038, 0.0),
        bevel=0.002,
        segments=2,
        mat_idx=1,
    )
    _add_cylinder(
        bm_h,
        radius1=0.014,
        radius2=0.014,
        depth=0.078,
        segments=20,
        center=(-0.034, 0.0, 0.0),
        rot_euler=(0.0, math.radians(90.0), 0.0),
        mat_idx=1,
    )

    handle_mesh = _create_mesh_obj(
        "Door_Handle_Crimson",
        bm_h,
        [mats["crimson"], mats["titanium"], mats["dark_metal"]],
        col,
        location=(0.0, 0.0, 0.0),
        parent=handle_pivot,
        smooth=True,
    )

    # Mechanical stainless linkage rod & bellcrank inside door cavity (translates with handle torque!)
    bm_link = bmesh.new()
    _add_cylinder(
        bm_link,
        radius1=0.009,
        radius2=0.009,
        depth=0.72,
        segments=16,
        center=(0.0, 0.0, 0.0),
        bevel=0.001,
        mat_idx=0,
    )
    for cz_c in (-0.34, +0.34):
        _add_beveled_box(
            bm_link,
            size=(0.026, 0.032, 0.044),
            center=(0.0, 0.0, cz_c),
            bevel=0.002,
            segments=2,
            mat_idx=1,
        )
    linkage_obj = _create_mesh_obj(
        "Door_Handle_LinkageRod",
        bm_link,
        [mats["titanium"], mats["dark_metal"]],
        col,
        location=(pivot_loc[0] - 0.072, pivot_loc[1] - 0.072, pivot_loc[2]),
        parent=door_root,
        smooth=True,
    )

    # Animate handle pivot & linkage rod with exact C.handle_rot_deg_at(f)
    handle_frames = _sample_frames(
        total_frames,
        [
            (40, 300, 2),      # Beat 1 trembling desperate yanks
            (715, 855, 4),     # Beat 3 tension quiver
            (1248, 1300, 2),   # Beat 5 crisp 180-deg upward unlock snap!
        ],
        base_step=12,
    )
    base_link_z = pivot_loc[2]
    for f in handle_frames:
        rot_rad = math.radians(C.handle_rot_deg_at(f))
        handle_pivot.rotation_euler = (rot_rad, 0.0, 0.0)
        handle_pivot.keyframe_insert(data_path="rotation_euler", frame=f)
        # Crank pin vertical stroke drives internal torque rod smoothly
        linkage_obj.location = (
            pivot_loc[0] - 0.072,
            pivot_loc[1] - 0.072 * math.cos(rot_rad),
            base_link_z - 0.068 * math.sin(rot_rad),
        )
        linkage_obj.keyframe_insert(data_path="location", frame=f)

    return handle_pivot, handle_mesh, linkage_obj


def _build_articulated_hinge_arm(
    col: bpy.types.Collection,
    hinge_pivot: bpy.types.Object,
    door_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> list[bpy.types.Object]:
    """
    Build the heavy forged twin-yoke articulated steel hinge arm linking `DOOR_HINGE_WORLD`
    to the forward edge of the plug door. Uses a telescoping forged sleeve + chrome guide bar
    tracking `C.door_inward_m_at(f)` and `C.door_swing_deg_at(f)` with 0.000mm detachment!
    """
    hinge_mats = [mats["titanium"], mats["dark_metal"]]
    objs: list[bpy.types.Object] = []

    # 1) Main vertical forged steel hinge post & clevis knuckles at Door_Hinge_Pivot
    bm_p = bmesh.new()
    _add_cylinder(
        bm_p,
        radius1=0.026,
        radius2=0.026,
        depth=1.06,
        segments=24,
        center=(0.0, 0.0, 0.0),
        bevel=0.002,
        mat_idx=0,
    )
    for kz in (-0.42, -0.34, +0.34, +0.42):
        _add_cylinder(
            bm_p,
            radius1=0.038,
            radius2=0.038,
            depth=0.038,
            segments=24,
            center=(0.0, 0.0, kz),
            bevel=0.002,
            mat_idx=1,
        )
    # Structural gusset web tying upper and lower hinge knuckles
    _add_beveled_box(
        bm_p,
        size=(0.028, 0.052, 0.72),
        center=(-0.018, +0.020, 0.0),
        bevel=0.002,
        segments=2,
        mat_idx=1,
    )
    post_obj = _create_mesh_obj(
        "Door_Hinge_Post",
        bm_p,
        hinge_mats,
        col,
        location=(0.0, 0.0, 0.0),
        parent=hinge_pivot,
        smooth=True,
    )
    objs.append(post_obj)

    # 2) Twin upper & lower articulated gooseneck outer sleeves + door-mounted chrome guide bars
    arm_frames = _sample_frames(total_frames, [(1285, 1455, 2), (55, 275, 4)], base_step=20)
    for tag, z_arm in (("Upper", +0.38), ("Lower", -0.38)):
        # Outer forged yoke barrel pivoted at (0, 0, z_arm) on Door_Hinge_Pivot
        bm_out = bmesh.new()
        _add_beveled_box(
            bm_out,
            size=(0.135, 0.044, 0.056),
            center=(+0.052, 0.0, 0.0),
            bevel=0.003,
            segments=2,
            mat_idx=0,
        )
        # Beveled collar & reinforcement ribs
        _add_beveled_box(
            bm_out,
            size=(0.024, 0.056, 0.068),
            center=(+0.112, 0.0, 0.0),
            bevel=0.002,
            segments=2,
            mat_idx=1,
        )
        outer_arm = _create_mesh_obj(
            f"Door_Hinge_OuterArm_{tag}",
            bm_out,
            hinge_mats,
            col,
            location=(0.0, 0.0, z_arm),
            parent=hinge_pivot,
            smooth=True,
        )
        objs.append(outer_arm)

        # Inner machined steel guide bar + forward door clevis mounted on Door_Root at (-0.02, +0.42, z_arm)
        bm_in = bmesh.new()
        _add_beveled_box(
            bm_in,
            size=(0.240, 0.028, 0.036),
            center=(-0.115, 0.0, 0.0),
            bevel=0.002,
            segments=2,
            mat_idx=0,
        )
        # Door-side clevis pin hub
        _add_cylinder(
            bm_in,
            radius1=0.028,
            radius2=0.028,
            depth=0.064,
            segments=20,
            center=(0.0, 0.0, 0.0),
            bevel=0.002,
            mat_idx=1,
        )
        inner_arm = _create_mesh_obj(
            f"Door_Hinge_InnerArm_{tag}",
            bm_in,
            hinge_mats,
            col,
            location=(-0.02, +0.42, z_arm),
            parent=door_root,
            smooth=True,
        )
        objs.append(inner_arm)

        # Keyframe exact alignment angle between hinge pin (0, 0) and door clevis (0.08 + inw, -0.04)
        for f in arm_frames:
            inw = C.door_inward_m_at(f)
            ang = math.atan2(-0.04, 0.08 + inw)
            outer_arm.rotation_euler = (0.0, 0.0, ang)
            outer_arm.keyframe_insert(data_path="rotation_euler", frame=f)
            inner_arm.rotation_euler = (0.0, 0.0, ang)
            inner_arm.keyframe_insert(data_path="rotation_euler", frame=f)

    return objs


def _build_beat6_escape_slide(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """
    Build Beat 6's multi-chamber beveled high-visibility aviation-yellow inflatable escape slide
    unfurling cleanly outward (-X) and downward (-Z) from the open door sill (`f >= 1535`).
    Strictly `CONSTANT` hidden before `f = 1535`!
    """
    bm = bmesh.new()
    # Local origin sits right at the door sill girt bar: (-1.74, 0.0, 0.06).
    # Chute extends along local +U = (-cos(36°), 0, -sin(36°)) -> we build along local -X, -Z!
    slope_rad = math.radians(36.0)
    ux = -math.cos(slope_rad)
    uz = -math.sin(slope_rad)
    nx = -uz  # Upward-outward normal to chute
    nz = ux

    chute_len = 3.85
    half_w = 0.56
    tube_r = 0.145
    n_len = 18
    n_circ = 20

    # Material slots: 0 = aviation slide yellow, 1 = silver-gray ballistic trough, 2 = white emergency LED strip
    # 1) Twin inflated tubular side rails with segmented pneumatic baffle pinches
    for side_s in (-1.0, +1.0):
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_len + 1):
            t = i / n_len
            s = t * chute_len
            # Subtle segmented chamber rib pinch every 3 rings
            pinch = 0.90 if (i % 3 == 0 and 0 < i < n_len) else 1.0
            r_cur = tube_r * pinch * (0.85 if i == 0 else (0.92 if i == n_len else 1.0))
            cx = s * ux + 0.08 * nx
            cz = s * uz + 0.08 * nz
            cy = side_s * (half_w + tube_r * 0.55)
            ring: list[bmesh.types.BMVert] = []
            for k in range(n_circ):
                th = (2.0 * math.pi * k) / n_circ
                vy = cy + r_cur * math.cos(th)
                vn = r_cur * math.sin(th)
                ring.append(bm.verts.new((cx + vn * nx, vy, cz + vn * nz)))
            rings.append(ring)

        for i in range(n_len):
            for k in range(n_circ):
                kn = (k + 1) % n_circ
                f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
                f.material_index = 0
        # End caps
        f_start = bm.faces.new(list(reversed(rings[0])))
        f_start.material_index = 0
        f_end = bm.faces.new(rings[-1])
        f_end.material_index = 0

    # 2) Central quilted ballistic-nylon slide floor & cross-baffle bolster ribs
    for i in range(n_len):
        s0 = (i / n_len) * chute_len
        s1 = ((i + 1) / n_len) * chute_len
        sm = 0.5 * (s0 + s1)
        seg_l = (s1 - s0) * 0.98
        _add_beveled_box(
            bm,
            size=(seg_l, half_w * 2.0, 0.095),
            center=(sm * ux - 0.01 * nx, 0.0, sm * uz - 0.01 * nz),
            bevel=0.012,
            segments=2,
            mat_idx=1,
            rot_euler=(0.0, -slope_rad, 0.0),
        )

    # 3) Header girt-bar mounting apron at door sill + flared bottom deceleration pad
    _add_beveled_box(
        bm,
        size=(0.24, half_w * 2.35, 0.14),
        center=(0.04, 0.0, -0.02),
        bevel=0.022,
        segments=2,
        mat_idx=0,
    )
    _add_beveled_box(
        bm,
        size=(0.52, half_w * 2.30, 0.18),
        center=(chute_len * ux, 0.0, chute_len * uz - 0.04),
        bevel=0.032,
        segments=2,
        mat_idx=0,
        rot_euler=(0.0, -math.radians(14.0), 0.0),
    )

    # 4) Twin emergency white LED guide strips along inside top of both yellow rails
    for side_s in (-1.0, +1.0):
        _add_beveled_box(
            bm,
            size=(chute_len * 0.92, 0.018, 0.014),
            center=(0.5 * chute_len * ux + 0.19 * nx, side_s * (half_w + 0.02), 0.5 * chute_len * uz + 0.19 * nz),
            bevel=0.002,
            segments=1,
            mat_idx=2,
            rot_euler=(0.0, -slope_rad, 0.0),
        )

    slide_obj = _create_mesh_obj(
        "Door_Escape_Slide_Pack",
        bm,
        [mats["slide_yellow"], mats["slide_trough"], mats["slide_led"]],
        col,
        location=(C.DOOR_X_CLOSED - 0.08, C.DOOR_Y_CENTER, C.DOOR_Z_BOTTOM + 0.02),
        parent=None,
        smooth=True,
    )

    # Strictly hidden before f=1535, then rapid pneumatic unfurl over f=1535..1568!
    _set_constant_visibility(slide_obj, [(1, True), (1534, True), (1535, False)])
    for f in range(1535, 1572, 3):
        u = C.smootherstep(1535.0, 1568.0, float(f))
        slide_obj.scale = (C.lerp(0.18, 1.0, u), C.lerp(0.72, 1.0, u), C.lerp(0.25, 1.0, u))
        slide_obj.keyframe_insert(data_path="scale", frame=f)
    slide_obj.scale = (1.0, 1.0, 1.0)
    slide_obj.keyframe_insert(data_path="scale", frame=1572)

    return slide_obj


# ── Component 2: 8.2 PSI Cabin Pressure Vectors & 150-lb Pull Counter-Vector ──


def _build_tapered_arrow_bmesh(
    length: float,
    shaft_r_tail: float,
    shaft_r_neck: float,
    head_len: float,
    head_r: float,
    point_dir_x: float = -1.0,
) -> bmesh.types.BMesh:
    """Build a sleek beveled aerodynamic 3D arrow pointing along `point_dir_x * X`."""
    bm = bmesh.new()
    shaft_len = max(0.04, length - head_len)
    # Build centered along +X then mirror if pointing -X
    # Tail at x = -length/2, tip at x = +length/2
    x_tail = -0.5 * length
    x_neck = x_tail + shaft_len
    x_tip = +0.5 * length

    # Revolve crisp 24-gon profile with beveled tail & collar
    prof = [
        (x_tail, 0.002),
        (x_tail + 0.006, shaft_r_tail),
        (x_neck - 0.006, shaft_r_neck),
        (x_neck, shaft_r_neck * 1.10),
        (x_neck + 0.004, head_r),
        (x_tip - 0.005, head_r * 0.10),
        (x_tip, 0.0015),
    ]
    n_seg = 24
    rings: list[list[bmesh.types.BMVert]] = []
    for px, pr in prof:
        x_signed = px * point_dir_x
        ring: list[bmesh.types.BMVert] = []
        for k in range(n_seg):
            th = (2.0 * math.pi * k) / n_seg
            ring.append(bm.verts.new((x_signed, pr * math.cos(th), pr * math.sin(th))))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index = 0
    f0 = bm.faces.new(list(reversed(rings[0])))
    f0.material_index = 0
    f1 = bm.faces.new(rings[-1])
    f1.material_index = 0
    return bm


def _build_pressure_vectors(
    col: bpy.types.Collection,
    total_frames: int,
) -> tuple[list[bpy.types.Object], bpy.types.Object, bpy.types.Node, bpy.types.Node]:
    """
    Build 16 glowing amber-orange 8.2 PSI force arrows (4x4 grid pressing outward `-X` against
    the interior door face) + 1 minimal crimson `150 lbs` counter-arrow pointing `+X` from the handle!
    """
    amber_mat, amber_alpha = M.make_pressure_arrow_mat(
        "Mat_Pressure_Arrow_Amber", rgb=(1.0, 0.56, 0.14), strength=2.55
    )
    crimson_mat, crimson_alpha = M.make_pressure_arrow_mat(
        "Mat_Counter_Arrow_Crimson", rgb=(1.0, 0.14, 0.18), strength=2.85
    )

    ys = (-0.30, -0.10, +0.10, +0.30)
    zs = (0.34, 0.74, 1.14, 1.54)
    base_x = -1.32  # Tip at -1.48, tail at -1.16 (cleanly between passenger & door!)

    arrows: list[bpy.types.Object] = []
    surge_frames = _sample_frames(total_frames, [(458, 1066, 6)], base_step=60)

    idx = 0
    for r_i, zv in enumerate(zs):
        for c_i, yv in enumerate(ys):
            bm = _build_tapered_arrow_bmesh(
                length=0.32,
                shaft_r_tail=0.008,
                shaft_r_neck=0.015,
                head_len=0.092,
                head_r=0.032,
                point_dir_x=-1.0,
            )
            arr_obj = _create_mesh_obj(
                f"Pressure_Arrow_{idx + 1:02d}",
                bm,
                [amber_mat],
                col,
                location=(base_x, yv, zv),
                parent=None,
                smooth=True,
                visible_shadow=False,
            )
            _set_constant_visibility(arr_obj, [(1, True), (457, True), (458, False), (1065, True)])

            phase = (r_i * 0.65) + (c_i * 0.45)
            for f in surge_frames:
                if 458 <= f <= 1065:
                    # Smooth harmonic surge pressing outward (-X) against the plug door
                    surge = -0.042 * (0.5 + 0.5 * math.sin(f * 0.14 + phase))
                    arr_obj.location = (base_x + surge, yv, zv)
                    arr_obj.keyframe_insert(data_path="location", frame=f)
            arrows.append(arr_obj)
            idx += 1

    # Single minimal crimson counter-arrow pointing +X (150 lbs human pull vs 20,000 lbs wall!)
    bm_c = _build_tapered_arrow_bmesh(
        length=0.22,
        shaft_r_tail=0.006,
        shaft_r_neck=0.011,
        head_len=0.068,
        head_r=0.023,
        point_dir_x=+1.0,
    )
    counter_x = -1.36
    counter_y = C.HANDLE_GRIP_CLOSED[1]
    counter_z = C.HANDLE_GRIP_CLOSED[2] + 0.06
    counter_obj = _create_mesh_obj(
        "Pressure_Counter_Arrow_150lb",
        bm_c,
        [crimson_mat],
        col,
        location=(counter_x, counter_y, counter_z),
        parent=None,
        smooth=True,
        visible_shadow=False,
    )
    _set_constant_visibility(counter_obj, [(1, True), (594, True), (595, False), (1065, True)])
    for f in surge_frames:
        if 595 <= f <= 1065:
            pull_pulse = +0.026 * (0.5 + 0.5 * math.sin(f * 0.22))
            counter_obj.location = (counter_x + pull_pulse, counter_y, counter_z)
            counter_obj.keyframe_insert(data_path="location", frame=f)

    # Animate shared pressure arrow alpha nodes from C.pressure_arrows_alpha_at(f)
    alpha_frames = _sample_frames(total_frames, [(455, 650, 5), (935, 1068, 5)], base_step=30)
    amber_samples = [(f, C.pressure_arrows_alpha_at(f)) for f in alpha_frames]
    crimson_samples = [
        (f, C.pressure_arrows_alpha_at(f) * C.smootherstep(595.0, 640.0, float(f)))
        for f in alpha_frames
    ]
    _set_value_node_keyframes(amber_alpha, amber_samples)
    _set_value_node_keyframes(crimson_alpha, crimson_samples)

    return arrows, counter_obj, amber_alpha, crimson_alpha


# ── Component 3: 5 Sleek Holographic Wireframe SUVs + 24 Shatter Shards ──


def _build_suv_mesh_bmesh() -> bmesh.types.BMesh:
    """
    Build a crisp, unmistakable, beveled modern SUV body silhouette facing `+X`
    (length 2.10m, width 0.88m, height 0.76m — true Range Rover / Escalade proportions
    sized for zero overlap across `C.SUV_FORMATIONS`!):
      - Lofted multi-station hood, raked windshield, cabin roof, rear hatch, and bumper lines
      - Raised wheel-arch flares + 4 beveled multi-spoke wheels
      - Twin roof rails, horizontal LED headlight & taillight bars, front slatted grille, side mirrors
    """
    bm = bmesh.new()

    # Cross-section loft along X (rear -1.05 .. front +1.05):
    # Each station defines an 8-point symmetric loop (z_bot, z_belt, z_roof, hw_bot, hw_belt, hw_roof)
    stations = [
        # (x,     z_bot, z_belt, z_roof, hw_bot, hw_belt, hw_roof)
        (-1.05, -0.18, +0.04, +0.08, 0.36, 0.40, 0.36),   # Rear bumper bullnose
        (-0.98, -0.21, +0.08, +0.31, 0.42, 0.43, 0.34),   # Rear liftgate / hatch slope
        (-0.82, -0.22, +0.09, +0.35, 0.44, 0.44, 0.35),   # Rear spoiler / D-pillar top
        (-0.34, -0.22, +0.10, +0.36, 0.44, 0.44, 0.36),   # C-pillar / mid cabin
        (+0.18, -0.22, +0.10, +0.35, 0.44, 0.44, 0.35),   # B-pillar / A-pillar roof header
        (+0.48, -0.21, +0.10, +0.11, 0.43, 0.43, 0.40),   # Base of raked windshield / hood cowl
        (+0.92, -0.20, +0.06, +0.07, 0.41, 0.41, 0.38),   # Sculpted hood front edge
        (+1.05, -0.17, -0.02, +0.01, 0.36, 0.38, 0.34),   # Front grille & bumper nose
    ]

    rings: list[list[bmesh.types.BMVert]] = []
    for sx, zb, zm, zt, hwb, hwm, hwt in stations:
        # 8-vertex closed cross-section loop (counter-clockwise looking from +X)
        pts = [
            (sx, -hwb * 0.88, zb),
            (sx, +hwb * 0.88, zb),
            (sx, +hwb, zb + 0.05),
            (sx, +hwm, zm),
            (sx, +hwt, zt),
            (sx, -hwt, zt),
            (sx, -hwm, zm),
            (sx, -hwb, zb + 0.05),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    n_loop = 8
    for i in range(len(rings) - 1):
        for k in range(n_loop):
            kn = (k + 1) % n_loop
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index = 0
    f_rear = bm.faces.new(list(reversed(rings[0])))
    f_rear.material_index = 0
    f_front = bm.faces.new(rings[-1])
    f_front.material_index = 0

    # Bevel body edges for crisp Fresnel highlight lines
    body_edges = list(bm.edges)
    bmesh.ops.bevel(
        bm,
        geom=body_edges,
        offset=0.018,
        offset_type="OFFSET",
        segments=2,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )

    # Twin longitudinal roof-rack rails
    for sy in (-1.0, +1.0):
        _add_beveled_box(
            bm,
            size=(0.94, 0.026, 0.028),
            center=(-0.32, sy * 0.30, +0.375),
            bevel=0.004,
            segments=2,
            mat_idx=0,
        )

    # Side-view mirrors
    for sy in (-1.0, +1.0):
        _add_beveled_box(
            bm,
            size=(0.085, 0.095, 0.055),
            center=(+0.34, sy * 0.465, +0.135),
            bevel=0.008,
            segments=2,
            mat_idx=0,
        )

    # Front horizontal slatted grille bars + crisp LED headlight blades
    for gz in (-0.11, -0.06, -0.01):
        _add_beveled_box(
            bm,
            size=(0.024, 0.56, 0.016),
            center=(+1.052, 0.0, gz),
            bevel=0.003,
            segments=1,
            mat_idx=0,
        )
    for sy in (-1.0, +1.0):
        # Headlight bars
        _add_beveled_box(
            bm,
            size=(0.045, 0.17, 0.036),
            center=(+1.028, sy * 0.30, +0.025),
            bevel=0.005,
            segments=2,
            mat_idx=0,
        )
        # Rear LED taillight wraparound blades
        _add_beveled_box(
            bm,
            size=(0.040, 0.16, 0.045),
            center=(-1.025, sy * 0.31, +0.065),
            bevel=0.005,
            segments=2,
            mat_idx=0,
        )

    # Raised hood power-dome accent + window-frame beltline ribs for unmistakable hologram read
    _add_beveled_box(
        bm,
        size=(0.44, 0.54, 0.018),
        center=(+0.70, 0.0, +0.095),
        bevel=0.006,
        segments=2,
        mat_idx=0,
        rot_euler=(0.0, math.radians(5.5), 0.0),
    )

    # 4 Flared wheel-arch eyebrows + 4 beveled multi-spoke SUV wheels!
    for ax_x in (-0.62, +0.62):
        for sy in (-1.0, +1.0):
            # Flared wheel arch eyebrow
            for ai in range(7):
                ang = math.radians(15.0 + ai * 25.0)
                ex = ax_x + 0.195 * math.cos(ang)
                ez = -0.21 + 0.195 * math.sin(ang)
                _add_beveled_box(
                    bm,
                    size=(0.068, 0.044, 0.026),
                    center=(ex, sy * 0.445, ez),
                    bevel=0.004,
                    segments=1,
                    mat_idx=0,
                    rot_euler=(0.0, -ang + math.radians(90.0), 0.0),
                )

            # Beveled outer tire barrel (aligned with Y axle)
            wy = sy * 0.405
            wz = -0.215
            _add_cylinder(
                bm,
                radius1=0.162,
                radius2=0.162,
                depth=0.112,
                segments=24,
                center=(ax_x, wy, wz),
                rot_euler=(math.radians(90.0), 0.0, 0.0),
                bevel=0.014,
                mat_idx=0,
            )
            # Alloy hub center + 5 structural spokes on exterior wheel face
            _add_cylinder(
                bm,
                radius1=0.044,
                radius2=0.040,
                depth=0.020,
                segments=12,
                center=(ax_x, wy + sy * 0.056, wz),
                rot_euler=(math.radians(90.0), 0.0, 0.0),
                mat_idx=0,
            )
            for sp_i in range(5):
                sp_a = math.radians(sp_i * 72.0)
                _add_beveled_box(
                    bm,
                    size=(0.115, 0.014, 0.020),
                    center=(
                        ax_x + 0.064 * math.cos(sp_a),
                        wy + sy * 0.058,
                        wz + 0.064 * math.sin(sp_a),
                    ),
                    bevel=0.002,
                    segments=1,
                    mat_idx=0,
                    rot_euler=(0.0, -sp_a, 0.0),
                )

    return bm


def _build_5_holographic_suvs_and_shards(
    col: bpy.types.Collection,
    total_frames: int,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Node], bpy.types.Node]:
    """
    Build all 5 holographic wireframe SUVs at `C.SUV_FORMATIONS` facing `+X` toward the plug door,
    with crisp hydraulic slam-in locks (`f=672..756`) and explosive shatter-dissolve (`f=975..1065`)
    releasing 24 glowing cyan-gold angular shatter shards!
    """
    suvs: list[bpy.types.Object] = []
    suv_alphas: list[bpy.types.Node] = []

    suv_frames = _sample_frames(
        total_frames,
        [
            (640, 775, 2),    # Slam-in formation locks + damped overshoot
            (968, 1088, 3),   # Shatter-dissolve expansion & fade
        ],
        base_step=16,
    )

    for i, (sx, sy, sz, lock_f) in enumerate(C.SUV_FORMATIONS):
        mat_i, alpha_i = M.make_holographic_suv_mat(
            f"Mat_Holo_SUV_{i + 1:02d}",
            edge_rgb=(0.16, 0.92, 1.0),
            core_rgb=(1.0, 0.72, 0.20),
            base_strength=2.25,
        )
        suv_alphas.append(alpha_i)

        bm_suv = _build_suv_mesh_bmesh()
        suv_obj = _create_mesh_obj(
            f"Holo_SUV_{i + 1:02d}",
            bm_suv,
            [mat_i],
            col,
            location=(sx, sy, sz),
            parent=None,
            smooth=True,
            visible_shadow=False,
        )
        # Strictly hidden before spawn window & after full shatter dissolve
        start_vis = max(1, int(lock_f) - 32)
        end_vis = min(total_frames, 1040 + i * 12)
        _set_constant_visibility(
            suv_obj,
            [(1, True), (start_vis - 1, True), (start_vis, False), (end_vis, True)],
        )

        # Animate slam-in lock + subtle damped impact rebound + shatter-dissolve drift
        alpha_samples: list[tuple[int, float]] = []
        shatter_start = 975.0 + i * 14.0
        shatter_end = 1030.0 + i * 12.0

        for f in suv_frames:
            vis = C.suv_visibility_at(float(f), i)
            alpha_samples.append((f, vis))
            if start_vis - 2 <= f <= end_vis + 2:
                # Slam-in slide from -1.25m aft along X
                in_u = C.smootherstep(lock_f - 28.0, lock_f, float(f))
                slide_x = C.lerp(-1.25, 0.0, in_u)
                # Crisp spring-damped hydraulic lock recoil after lock_f
                recoil_x = 0.0
                if lock_f <= f <= lock_f + 18.0:
                    dt = f - lock_f
                    recoil_x = 0.075 * math.exp(-dt * 0.24) * math.sin(dt * 0.72)
                # Subtle hover micro-vibration under 20,000 lb load during Beat 3
                hover_z = 0.016 * math.sin(f * 0.13 + i * 1.4) if (lock_f < f < shatter_start) else 0.0

                # Shatter dissolve expansion & drift outward/upward
                out_u = C.smootherstep(shatter_start, shatter_end, float(f))
                drift_x = -0.68 * out_u
                drift_z = +0.52 * out_u
                sc_in = C.lerp(0.80, 1.0, in_u)
                sc_out = C.lerp(1.0, 1.14, out_u)
                sc = sc_in * sc_out

                suv_obj.location = (sx + slide_x + recoil_x + drift_x, sy, sz + hover_z + drift_z)
                suv_obj.scale = (sc, sc, sc)
                suv_obj.rotation_euler = (0.0, math.radians(-8.5 * out_u), math.radians((i - 2) * 3.5 * out_u))
                suv_obj.keyframe_insert(data_path="location", frame=f)
                suv_obj.keyframe_insert(data_path="scale", frame=f)
                suv_obj.keyframe_insert(data_path="rotation_euler", frame=f)

        _set_value_node_keyframes(alpha_i, alpha_samples)
        suvs.append(suv_obj)

    # 24 Beveled Glowing Cyan-Gold Shatter Shards bursting away during Beat 4A (f=975..1075)!
    shard_mat, shard_alpha = M.make_holographic_suv_mat(
        "Mat_Holo_SUV_Shatter_Shards",
        edge_rgb=(0.14, 0.96, 1.0),
        core_rgb=(0.65, 0.95, 1.0),
        base_strength=2.8,
    )
    rng = random.Random(17017)
    shards: list[bpy.types.Object] = []
    shard_frames = list(range(972, 1084, 4)) + [1084]

    for s_idx in range(24):
        src_x, src_y, src_z, _ = C.SUV_FORMATIONS[s_idx % len(C.SUV_FORMATIONS)]
        ox = src_x + rng.uniform(-0.75, 0.75)
        oy = src_y + rng.uniform(-0.38, 0.38)
        oz = src_z + rng.uniform(-0.28, 0.28)

        # Irregular beveled angular hologram polygon shard
        bm_sh = bmesh.new()
        sx_sz = rng.uniform(0.08, 0.22)
        sy_sz = rng.uniform(0.06, 0.18)
        sz_sz = rng.uniform(0.012, 0.032)
        ret = bmesh.ops.create_cube(bm_sh, size=1.0)
        for v in ret["verts"]:
            v.co.x *= sx_sz * rng.uniform(0.7, 1.35)
            v.co.y *= sy_sz * rng.uniform(0.7, 1.35)
            v.co.z *= sz_sz
        bmesh.ops.bevel(
            bm_sh,
            geom=list(bm_sh.edges),
            offset=0.003,
            offset_type="OFFSET",
            segments=1,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f_bm in bm_sh.faces:
            f_bm.material_index = 0

        sh_obj = _create_mesh_obj(
            f"Holo_SUV_Shard_{s_idx + 1:02d}",
            bm_sh,
            [shard_mat],
            col,
            location=(ox, oy, oz),
            parent=None,
            smooth=False,
            visible_shadow=False,
        )
        t0 = 975 + (s_idx % 5) * 12 + rng.randint(0, 8)
        t1 = min(1082, t0 + rng.randint(48, 72))
        _set_constant_visibility(sh_obj, [(1, True), (t0 - 1, True), (t0, False), (t1 + 2, True)])

        vx = rng.uniform(-2.6, -0.7)
        vy = rng.uniform(-1.3, +1.3)
        vz = rng.uniform(+0.7, +2.4)
        rx0, ry0, rz0 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        vrx, vry, vrz = rng.uniform(-5.5, 5.5), rng.uniform(-5.5, 5.5), rng.uniform(-5.5, 5.5)

        for f in shard_frames:
            if t0 - 2 <= f <= t1 + 2:
                u = C.clamp((f - t0) / max(1.0, float(t1 - t0)), 0.0, 1.0)
                eu = u * (1.4 - 0.4 * u)
                sc = C.lerp(1.0, 0.12, u * u)
                sh_obj.location = (ox + vx * eu, oy + vy * eu, oz + vz * eu)
                sh_obj.rotation_euler = (rx0 + vrx * u, ry0 + vry * u, rz0 + vrz * u)
                sh_obj.scale = (sc, sc, sc)
                sh_obj.keyframe_insert(data_path="location", frame=f)
                sh_obj.keyframe_insert(data_path="rotation_euler", frame=f)
                sh_obj.keyframe_insert(data_path="scale", frame=f)
        shards.append(sh_obj)

    shard_alpha_samples = [
        (1, 0.0),
        (970, 0.0),
        (986, 1.0),
        (1032, 0.92),
        (1078, 0.0),
        (total_frames, 0.0),
    ]
    _set_value_node_keyframes(shard_alpha, shard_alpha_samples)

    return suvs, shards, suv_alphas, shard_alpha


# ── Component 4: 170-MPH Swirling Hurricane Wind Ribbons & Flying Safety Pamphlets ──


def _build_helical_ribbon_bmesh(
    pts: list[Vector],
    max_width: float,
    camber: float = 0.014,
) -> bmesh.types.BMesh:
    """
    Build a smooth, open-ended tapered aerodynamic wind-stream ribbon lofted along `pts`
    with subtle cross-sectional C-camber so thin slipstreams read cleanly from every angle.
    """
    bm = bmesh.new()
    n = len(pts)
    rows: list[tuple[bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert]] = []

    for i, p in enumerate(pts):
        t = i / max(1, n - 1)
        # Smooth aerodynamic taper to points at leading & trailing ends
        w = max_width * math.sin(math.pi * t) ** 0.72 + 0.003
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        side = tan.cross(ref).normalized()
        norm = side.cross(tan).normalized()

        v_l = bm.verts.new(p - side * (0.5 * w))
        v_m = bm.verts.new(p + norm * (camber * math.sin(math.pi * t)))
        v_r = bm.verts.new(p + side * (0.5 * w))
        rows.append((v_l, v_m, v_r))

    for i in range(n - 1):
        a0, b0, c0 = rows[i]
        a1, b1, c1 = rows[i + 1]
        f1 = bm.faces.new((a0, b0, b1, a1))
        f2 = bm.faces.new((b0, c0, c1, b1))
        f1.material_index = 0
        f2.material_index = 0
    return bm


def _build_hurricane_wind_and_papers(
    col: bpy.types.Collection,
    total_frames: int,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], bpy.types.Node]:
    """
    Build 14 sculpted curved helical 170-mph aerodynamic air-stream ribbons sweeping from
    the open doorway into the cabin & aft aisle + 12 fluttering laminated airline safety cards.
    Strictly `CONSTANT` hidden before `f = 1315` so Beats 1–4 are 100% spotless!
    """
    wind_mat, wind_alpha = M.make_wind_ribbon_mat(
        "Mat_Hurricane_Wind_Ribbon", rgb=(0.86, 0.96, 1.0), strength=1.78
    )

    # Animate wind alpha directly from C.windstorm_intensity_at(f)
    w_alpha_frames = _sample_frames(total_frames, [(1310, 1405, 5), (1685, 1800, 8)], base_step=60)
    _set_value_node_keyframes(
        wind_alpha, [(f, C.windstorm_intensity_at(float(f))) for f in w_alpha_frames]
    )

    ribbons: list[bpy.types.Object] = []
    rng = random.Random(17170)
    wind_frames = list(range(1315, total_frames + 1, 5))
    if wind_frames[-1] != total_frames:
        wind_frames.append(total_frames)

    # 10 interior cabin-swirling vortex ribbons + 4 exterior fuselage slipstream ribbons (14 total!)
    for r_idx in range(14):
        pts: list[Vector] = []
        n_pts = 32
        is_exterior = r_idx >= 10
        z_base = 0.24 + (r_idx % 10) * 0.165 if not is_exterior else 0.35 + (r_idx - 10) * 0.42
        swirl_r = rng.uniform(0.12, 0.30)
        swirl_turns = rng.uniform(1.1, 1.9)
        phase0 = rng.uniform(0.0, 2.0 * math.pi)

        for k in range(n_pts):
            u = k / (n_pts - 1)
            if not is_exterior:
                # Sweeps from exterior doorway (-2.35, +0.35) inward into cabin (+0.55) and spirals aft (-Y)
                px = C.lerp(-2.35, +0.62, u ** 0.78) + swirl_r * 0.55 * math.cos(u * swirl_turns * 2.0 * math.pi + phase0)
                py = C.lerp(+0.38, -2.25, u ** 1.12) + 0.18 * math.sin(u * math.pi)
                pz = C.clamp(
                    z_base + swirl_r * math.sin(u * swirl_turns * 2.0 * math.pi + phase0) + 0.12 * u,
                    0.12,
                    2.25,
                )
            else:
                # High-speed exterior slipstream shearing past the open 84-deg plug door
                px = -2.15 - 0.45 * math.sin(u * math.pi) + 0.12 * math.cos(u * 4.5 + phase0)
                py = C.lerp(+1.65, -2.65, u)
                pz = z_base + 0.16 * math.sin(u * 5.0 + phase0)
            pts.append(Vector((px, py, pz)))

        bm_r = _build_helical_ribbon_bmesh(pts, max_width=rng.uniform(0.048, 0.088), camber=0.016)
        r_obj = _create_mesh_obj(
            f"Hurricane_Wind_Ribbon_{r_idx + 1:02d}",
            bm_r,
            [wind_mat],
            col,
            location=(0.0, 0.0, 0.0),
            parent=None,
            smooth=True,
            visible_shadow=False,
        )
        _set_constant_visibility(r_obj, [(1, True), (1314, True), (1315, False)])

        # Continuous smooth high-speed aerodynamic ripple/whip animation
        freq = rng.uniform(0.24, 0.38)
        ph = rng.uniform(0.0, 6.28)
        for f in wind_frames:
            intens = C.windstorm_intensity_at(float(f))
            # Gentle harmonic whipping so ribbons feel alive at 170 mph without teleport jumps
            dx = 0.09 * math.sin(f * freq + ph) * intens
            dy = -0.14 * math.cos(f * freq * 0.8 + ph) * intens
            dz = 0.06 * math.sin(f * freq * 1.15 + ph * 1.3) * intens
            r_obj.location = (dx, dy, dz)
            r_obj.rotation_euler = (
                math.radians(4.5 * math.sin(f * freq * 0.7 + ph) * intens),
                math.radians(3.5 * math.cos(f * freq * 0.9 + ph) * intens),
                0.0,
            )
            r_obj.scale = (1.0, C.lerp(0.65, 1.05, intens), 1.0)
            r_obj.keyframe_insert(data_path="location", frame=f)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=f)
            r_obj.keyframe_insert(data_path="scale", frame=f)
        ribbons.append(r_obj)

    # 12 Fluttering Laminated Airline Safety Cards & Loose Papers
    paper_mat_white = M.make_3layer_pbr(
        "Mat_SafetyCard_White",
        (0.92, 0.91, 0.87),
        (0.84, 0.82, 0.78),
        rough_lo=0.22,
        rough_hi=0.38,
        coat=0.28,
        noise_scale=24.0,
        bump_scale=110.0,
        bump_strength=0.04,
    )
    paper_mat_red = M.make_3layer_pbr(
        "Mat_SafetyCard_CrimsonStripe",
        (0.76, 0.07, 0.07),
        (0.58, 0.05, 0.05),
        rough_lo=0.24,
        rough_hi=0.38,
        coat=0.26,
        noise_scale=22.0,
        bump_scale=110.0,
        bump_strength=0.04,
    )
    paper_mat_navy = M.make_3layer_pbr(
        "Mat_SafetyCard_NavyHeader",
        (0.06, 0.14, 0.30),
        (0.04, 0.10, 0.22),
        rough_lo=0.24,
        rough_hi=0.40,
        coat=0.25,
        noise_scale=22.0,
        bump_scale=110.0,
        bump_strength=0.04,
    )
    paper_mats = [paper_mat_white, paper_mat_red, paper_mat_navy]

    papers: list[bpy.types.Object] = []
    for p_idx in range(12):
        # Curved fluttering laminated card (5x5 grid with S-bend camber, solid thickness)
        bm_p = bmesh.new()
        pw = rng.uniform(0.15, 0.21)
        ph_c = rng.uniform(0.21, 0.28)
        bend_a = rng.uniform(0.016, 0.032)
        thick = 0.0022
        nu, nv = 6, 8
        top_grid: list[list[bmesh.types.BMVert]] = []
        bot_grid: list[list[bmesh.types.BMVert]] = []
        for iu in range(nu + 1):
            tu = iu / nu - 0.5
            row_t: list[bmesh.types.BMVert] = []
            row_b: list[bmesh.types.BMVert] = []
            for iv in range(nv + 1):
                tv = iv / nv - 0.5
                z_curve = bend_a * math.sin(tv * math.pi * 1.4) + 0.008 * math.cos(tu * math.pi)
                row_t.append(bm_p.verts.new((tu * pw, tv * ph_c, z_curve + thick * 0.5)))
                row_b.append(bm_p.verts.new((tu * pw, tv * ph_c, z_curve - thick * 0.5)))
            top_grid.append(row_t)
            bot_grid.append(row_b)

        for iu in range(nu):
            for iv in range(nv):
                # Printed safety-card band pattern: top header navy/red, middle white, bottom accent
                if iv >= nv - 2:
                    m_i = 1 if (p_idx % 2 == 0) else 2
                elif iv == 0:
                    m_i = 2 if (p_idx % 2 == 0) else 1
                else:
                    m_i = 0
                ft = bm_p.faces.new((
                    top_grid[iu][iv],
                    top_grid[iu + 1][iv],
                    top_grid[iu + 1][iv + 1],
                    top_grid[iu][iv + 1],
                ))
                fb = bm_p.faces.new((
                    bot_grid[iu][iv],
                    bot_grid[iu][iv + 1],
                    bot_grid[iu + 1][iv + 1],
                    bot_grid[iu + 1][iv],
                ))
                ft.material_index = m_i
                fb.material_index = m_i

        p_obj = _create_mesh_obj(
            f"Wind_SafetyCard_{p_idx + 1:02d}",
            bm_p,
            paper_mats,
            col,
            location=(-1.40, -0.35, 1.00),
            parent=None,
            smooth=True,
        )
        _set_constant_visibility(p_obj, [(1, True), (1314, True), (1315, False)])

        # Helical cabin slipstream trajectory keeping clear of passenger's face (-1.01, +0.02, 1.62)
        orbit_cx = rng.uniform(-1.35, +0.35)
        orbit_cy = rng.uniform(-1.85, -0.45) if p_idx < 8 else rng.uniform(+0.55, +1.35)
        orbit_cz = rng.uniform(0.45, 2.05)
        rad_xy = rng.uniform(0.24, 0.52)
        rad_z = rng.uniform(0.14, 0.34)
        spd = rng.uniform(0.055, 0.095) * (1.0 if p_idx % 2 == 0 else -1.0)
        ph0 = rng.uniform(0.0, 6.28)
        tumble_x = rng.uniform(0.11, 0.22)
        tumble_y = rng.uniform(0.09, 0.19)
        tumble_z = rng.uniform(0.08, 0.17)

        for f in wind_frames:
            dt = float(f - 1315)
            u_ramp = C.smootherstep(1315.0, 1380.0, float(f))
            px = C.lerp(-1.55, orbit_cx + rad_xy * math.cos(dt * spd + ph0), u_ramp)
            py = C.lerp(-0.15, orbit_cy + rad_xy * 1.35 * math.sin(dt * spd + ph0), u_ramp)
            pz = C.clamp(
                C.lerp(0.85, orbit_cz + rad_z * math.sin(dt * spd * 1.4 + ph0), u_ramp),
                0.18,
                2.22,
            )
            p_obj.location = (px, py, pz)
            p_obj.rotation_euler = (
                dt * tumble_x + ph0,
                dt * tumble_y + ph0 * 0.7,
                dt * tumble_z + ph0 * 1.3,
            )
            p_obj.keyframe_insert(data_path="location", frame=f)
            p_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        papers.append(p_obj)

    return ribbons, papers, wind_alpha


# ── Master Entry Point ──


def build_plug_door_and_fx(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build and animate Episode #17's complete Hero Type-I Wedge Plug Door hierarchy,
    12 Titanium Door Stops, Machined Crimson Handle, Articulated Telescoping Hinge Arm,
    Beat 6 Escape Slide Pack, 8.2 PSI Pressure Vectors + 150-lb Counter-Vector,
    5 Holographic Wireframe SUVs + 24 Shatter Shards, and 170-MPH Wind Ribbons + 12 Safety Cards.
    """
    # Shared V14 3-layer Anti-Toy materials for the plug door & slide assembly
    stop_accent_mat, stop_glow_val = _make_xray_stop_accent_mat("Mat_Titanium_Stop_CyanAccent")
    mats: dict[str, bpy.types.Material] = {
        "ext_skin": M.make_3layer_pbr(
            "Mat_Door_Exterior_Enamel",
            (0.84, 0.86, 0.90),
            (0.72, 0.75, 0.80),
            rough_lo=0.22,
            rough_hi=0.38,
            metallic=0.28,
            coat=0.38,
            noise_scale=9.0,
            bump_scale=75.0,
            bump_strength=0.05,
        ),
        "titanium": M.make_brushed_metal_pbr(
            "Mat_Door_Brushed_Titanium",
            (0.56, 0.59, 0.64),
            (0.40, 0.43, 0.48),
            rough_lo=0.16,
            rough_hi=0.32,
            metallic=0.94,
            coat=0.18,
            stretch_axis=(1.0, 1.0, 16.0),
            bump_strength=0.09,
        ),
        "dark_metal": M.make_brushed_metal_pbr(
            "Mat_Door_Dark_Steel",
            (0.14, 0.15, 0.17),
            (0.08, 0.09, 0.11),
            rough_lo=0.22,
            rough_hi=0.38,
            metallic=0.90,
            coat=0.14,
            stretch_axis=(1.0, 14.0, 1.0),
            bump_strength=0.10,
        ),
        "rubber_seal": M.make_3layer_pbr(
            "Mat_Door_EPDM_RubberSeal",
            (0.045, 0.048, 0.052),
            (0.025, 0.027, 0.030),
            rough_lo=0.58,
            rough_hi=0.78,
            metallic=0.0,
            noise_scale=16.0,
            bump_scale=120.0,
            bump_strength=0.14,
        ),
        "int_liner": M.make_3layer_pbr(
            "Mat_Door_Interior_Composite",
            (0.84, 0.82, 0.77),
            (0.75, 0.73, 0.68),
            rough_lo=0.36,
            rough_hi=0.54,
            metallic=0.0,
            coat=0.08,
            noise_scale=12.0,
            bump_scale=130.0,
            bump_strength=0.07,
        ),
        "crimson": M.make_brushed_metal_pbr(
            "Mat_Door_Anodized_Crimson",
            (0.78, 0.045, 0.055),
            (0.54, 0.025, 0.032),
            rough_lo=0.18,
            rough_hi=0.32,
            metallic=0.82,
            coat=0.36,
            stretch_axis=(1.0, 16.0, 1.0),
            bump_strength=0.07,
        ),
        "hazard_chevron": _make_hazard_chevron_mat("Mat_Door_Hazard_Chevron"),
        "porthole_glass": M.make_borosilicate_glass(
            "Mat_Door_Porthole_Glass",
            tint_rgb=(0.90, 0.96, 1.0),
            roughness=0.022,
            ior=1.50,
            transmission=0.94,
            bump_strength=0.008,
        ),
        "stop_accent": stop_accent_mat,
        "slide_yellow": M.make_3layer_pbr(
            "Mat_EscapeSlide_AviationYellow",
            (0.95, 0.72, 0.03),
            (0.82, 0.58, 0.02),
            rough_lo=0.32,
            rough_hi=0.50,
            metallic=0.0,
            coat=0.14,
            noise_scale=14.0,
            bump_scale=105.0,
            bump_strength=0.11,
        ),
        "slide_trough": M.make_3layer_pbr(
            "Mat_EscapeSlide_SilverNylon",
            (0.62, 0.64, 0.67),
            (0.50, 0.52, 0.56),
            rough_lo=0.30,
            rough_hi=0.46,
            metallic=0.15,
            coat=0.16,
            noise_scale=18.0,
            bump_scale=140.0,
            bump_strength=0.09,
        ),
        "slide_led": M.make_emissive_mat("Mat_EscapeSlide_LED", (0.95, 0.98, 1.0), strength=3.6),
    }

    # ── 1) Master Kinematic Hierarchy: Door_Hinge_Pivot -> Door_Root ──
    hx, hy, hz = C.DOOR_HINGE_WORLD
    door_hinge_pivot = _make_empty(
        "Door_Hinge_Pivot", col, location=(hx, hy, hz), parent=None, display_size=0.20
    )
    door_closed_local = (
        C.DOOR_X_CLOSED - hx,  # +0.10
        C.DOOR_Y_CENTER - hy,  # -0.46
        C.DOOR_Z_CENTER - hz,  # 0.00
    )
    door_root = _make_empty(
        "Door_Root", col, location=door_closed_local, parent=door_hinge_pivot, display_size=0.22
    )

    # Animate Door_Hinge_Pivot outward swing & Door_Root inward translation (exact C.* curves!)
    door_frames = _sample_frames(
        total_frames,
        [
            (55, 120, 2),      # Beat 1 first yank 2mm rattle
            (204, 270, 2),     # Beat 1 second yank 2mm rattle
            (1288, 1460, 2),   # Beat 5 inward pull (+0.145m) + slow-mo unseal + 84-deg blast open!
            (1460, 1800, 6),   # Beat 5B-6 170-mph aerodynamic buffet
        ],
        base_step=24,
    )
    for f in door_frames:
        swing_rad = math.radians(C.door_swing_deg_at(float(f)))
        inw = C.door_inward_m_at(float(f))

        door_hinge_pivot.rotation_euler = (0.0, 0.0, -swing_rad)
        door_hinge_pivot.keyframe_insert(data_path="rotation_euler", frame=f)

        door_root.location = (door_closed_local[0] + inw, door_closed_local[1], door_closed_local[2])
        door_root.keyframe_insert(data_path="location", frame=f)

    # Animate glowing cyan accents on the 12 titanium stops synced to Beat 2–3 X-ray cutaway
    xray_frames = _sample_frames(total_frames, [(298, 362, 4), (905, 1028, 5)], base_step=30)
    _set_value_node_keyframes(
        stop_glow_val, [(f, C.fuselage_xray_at(float(f))) for f in xray_frames]
    )

    # ── 2) Build Plug Door Body, Porthole, 12 Stops, Interior Details, Handle, Hinge & Slide ──
    door_body, porthole_glass = _build_wedge_plug_door_body(col, door_root, mats)
    door_stops, frame_stops = _build_12_titanium_stops(col, door_root, mats)
    interior_hw, pressure_gauge, gauge_needle = _build_interior_details_and_gauge(
        col, door_root, mats, total_frames
    )
    handle_pivot, handle_mesh, linkage_rod = _build_hero_crimson_handle(
        col, door_root, mats, total_frames
    )
    hinge_arm_objs = _build_articulated_hinge_arm(
        col, door_hinge_pivot, door_root, mats, total_frames
    )
    escape_slide = _build_beat6_escape_slide(col, mats)

    # ── 3) Build 8.2 PSI Cabin Pressure Vectors + 150-lb Pull Counter-Vector ──
    pressure_arrows, counter_arrow, pressure_alpha, counter_alpha = _build_pressure_vectors(
        col, total_frames
    )

    # ── 4) Build 5 Sleek Holographic Wireframe SUVs + 24 Shatter Shards ──
    suvs, suv_shards, suv_alphas, shard_alpha = _build_5_holographic_suvs_and_shards(
        col, total_frames
    )

    # ── 5) Build 170-MPH Swirling Hurricane Wind Ribbons + 12 Flying Safety Cards ──
    wind_ribbons, wind_papers, wind_alpha = _build_hurricane_wind_and_papers(col, total_frames)

    return {
        "door_hinge_pivot": door_hinge_pivot,
        "door_root": door_root,
        "door_body": door_body,
        "door_porthole_glass": porthole_glass,
        "door_stops_door": door_stops,
        "door_stops_frame": frame_stops,
        "door_interior_hardware": interior_hw,
        "door_pressure_gauge": pressure_gauge,
        "door_pressure_gauge_needle": gauge_needle,
        "door_handle_pivot": handle_pivot,
        "door_handle_mesh": handle_mesh,
        "door_handle_linkage": linkage_rod,
        "door_hinge_arm": hinge_arm_objs,
        "door_escape_slide": escape_slide,
        "pressure_arrows": pressure_arrows,
        "counter_arrow": counter_arrow,
        "suvs": suvs,
        "suv_shards": suv_shards,
        "wind_ribbons": wind_ribbons,
        "wind_papers": wind_papers,
        "shader_nodes": {
            "stop_glow": stop_glow_val,
            "pressure_alpha": pressure_alpha,
            "counter_alpha": counter_alpha,
            "suv_alphas": suv_alphas,
            "shard_alpha": shard_alpha,
            "wind_alpha": wind_alpha,
        },
    }
