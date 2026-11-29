"""
heli_fuselage.py — True 1:1 Photorealistic Hollow-Cabin Airbus H145 Rescue Helicopter (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

True 1:1 Airbus H145 Proportions on `Heli_Root` (+X Right, -Y Nose Forward, +Y Tail Aft, +Z Up):
  - Length ~11.5 m (`Y = -3.65 .. +7.75 m`), Rotor Diameter `10.90 m` (`R = 5.45 m`), Skids flush at `Z = -1.10 m`.
  - HOLLOW open cabin with real cut-out panoramic windshield, chin windows & side-door windows framed by
    dark matte A/B-pillars so both olive-tactical pilots inside are clearly visible from exterior shots!
  - Weathered satin/matte Rescue Crimson & Off-White livery + angular matte-graphite anti-glare nose
    (ZERO cartoon round orange nose!), recessed dark-mesh twin-turbine intakes, heat-blued exhausts,
    rescue hoist winch, FLIR chin turret + searchlight, wire-strike cutters, and shrouded 8-blade Fenestron tail!
  - Articulated 4-blade bearingless rotor head with swashplate, pitch links, dynamic blade pitch + `+4.4 deg`
    flare coning flex, and subtle camera-ray radial motion-blur rotor disc (`visible_shadow = False`).
  - `Heli_Root` is created at World Identity `(0,0,0)` so cockpit, crew, clutch, and FX parent cleanly
    in exact local space before `animate_heli_root()` applies the unified 1800-frame flight trajectory!
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import heli_contract as C
import heli_materials as M


def link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def new_bmesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = True,
    no_shadow: bool = False,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    # Blender 5.3.0 rule: append materials BEFORE bm.to_mesh(mesh)!
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    if parent is not None:
        obj.parent = parent
    if no_shadow:
        obj.visible_shadow = False
    link_obj(obj, col)
    return obj


def add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    bevel_w: float = 0.012,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
    if bevel_w > 0.0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    rm = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ rm, verts=tmp.verts)
    vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()


def add_strut(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r1: float,
    r2: float | None = None,
    mat_idx: int = 0,
    segs: int = 12,
) -> None:
    if r2 is None:
        r2 = r1
    seg = p1 - p0
    length = seg.length
    if length < 1e-5:
        return
    mid = 0.5 * (p0 + p1)
    rm = seg.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=length,
        matrix=Matrix.Translation(mid) @ rm,
    )
    vs = set(res["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mat_idx


def _add_lofted_shell(
    bm: bmesh.types.BMesh,
    sections: list[tuple[float, list[tuple[float, float]]]],
    mat_fn: Any,
    close_front: bool = True,
    close_back: bool = True,
) -> None:
    """Loft smooth closed-ring aerospace fuselage/nose/boom sections along Y with custom material per quad."""
    rings: list[list[bmesh.types.BMVert]] = []
    for y_val, pts_xz in sections:
        ring = [bm.verts.new((x, y_val, z)) for x, z in pts_xz]
        rings.append(ring)
    n_pts = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_fn(f.calc_center_median(), i, j)
    if close_front:
        c0 = bm.verts.new((0.0, sections[0][0] - 0.04, sum(z for _, z in sections[0][1]) / n_pts))
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            f = bm.faces.new((rings[0][jn], rings[0][j], c0))
            f.material_index = mat_fn(f.calc_center_median(), 0, j)
    if close_back:
        c1 = bm.verts.new((0.0, sections[-1][0] + 0.04, sum(z for _, z in sections[-1][1]) / n_pts))
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            f = bm.faces.new((rings[-1][j], rings[-1][jn], c1))
            f.material_index = mat_fn(f.calc_center_median(), len(rings) - 1, j)


def _oval_ring(rx: float, z_bot: float, z_top: float, n: int = 16, flat_top: float = 0.0) -> list[tuple[float, float]]:
    zc = 0.5 * (z_bot + z_top)
    rz = 0.5 * (z_top - z_bot)
    pts: list[tuple[float, float]] = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        x = rx * math.cos(a)
        z = zc + rz * math.sin(a)
        if flat_top > 0.0 and z > z_top - flat_top:
            z = z_top - flat_top * 0.4
        pts.append((x, z))
    return pts


def _make_rotor_blur_disc_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_H145_RotorBlurDisc")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY"
    nt.links.new(sep.outputs["X"], mx.inputs[0])
    nt.links.new(sep.outputs["X"], mx.inputs[1])

    my = nt.nodes.new("ShaderNodeMath")
    my.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Y"], my.inputs[0])
    nt.links.new(sep.outputs["Y"], my.inputs[1])

    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(mx.outputs["Value"], r2.inputs[0])
    nt.links.new(my.outputs["Value"], r2.inputs[1])

    r_norm = nt.nodes.new("ShaderNodeMath")
    r_norm.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], r_norm.inputs[0])

    # Soft radial ring fade (0 at hub, peak near outer tips, 0 beyond R=5.45m)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.90
    mr.inputs["From Max"].default_value = C.HELI_ROTOR_RADIUS
    mr.inputs["To Min"].default_value = 0.04
    mr.inputs["To Max"].default_value = 0.14
    nt.links.new(r_norm.outputs["Value"], mr.inputs["Value"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    fac_cam = nt.nodes.new("ShaderNodeMath")
    fac_cam.operation = "MULTIPLY"
    nt.links.new(mr.outputs["Result"], fac_cam.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], fac_cam.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.045, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_cam.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_main_airframe(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: list[bpy.types.Material],
) -> bpy.types.Object:
    """
    True 1:1 Hollow-Cabin Airbus H145 Fuselage:
      mat 0 = Matte Rescue Crimson, mat 1 = Satin Off-White, mat 2 = Matte Graphite Anti-Glare,
      mat 3 = Dark Titanium / Steel, mat 4 = Heat-Blued Exhaust, mat 5 = Black Intake Mesh,
      mat 6 = Beacon Red Emissive, mat 7 = Searchlight Lens.
    """
    bm = bmesh.new()

    # 1. Angular Sculpted Airbus H145 Forward Nose Cone (Y = -3.65 .. -2.36 m, BELOW windshield!)
    # Flat matte-graphite anti-glare top brow + rescue off-white cheeks + crimson chin!
    nose_sections = [
        (-3.65, _oval_ring(0.18, 0.34, 0.56, 16, flat_top=0.04)),
        (-3.35, _oval_ring(0.46, 0.20, 0.72, 16, flat_top=0.06)),
        (-2.90, _oval_ring(0.76, 0.06, 0.86, 16, flat_top=0.08)),
        (-2.36, _oval_ring(0.98, -0.10, 0.94, 16, flat_top=0.10)),
    ]

    def _nose_mat(c: Vector, _i: int, _j: int) -> int:
        if c.z > 0.64 and abs(c.x) < 0.62:
            return 2  # Angular matte-graphite anti-glare brow (ZERO cartoon orange ball!)
        if c.z < 0.30:
            return 0  # Rescue crimson lower chin & belly
        return 1  # Weathered off-white upper nose flanks

    _add_lofted_shell(bm, nose_sections, _nose_mat, close_front=True, close_back=True)

    # 2. Hollow Cabin Structural Belly Tub (`Y = -2.38 .. +1.72 m`, `Z = -0.14 .. +0.16 m`) & Lower Side Sills
    add_box(bm, (0.0, -0.32, -0.06), (2.06, 4.10, 0.22), mat_idx=0, bevel_w=0.06)
    # Tapered lower cabin hull skirts (`X = +/-1.02`, below large side windows `Z = 0.06 .. 0.76 m`)
    for sx in (-1.0, +1.0):
        add_box(bm, (sx * 1.01, -0.30, 0.42), (0.11, 3.92, 0.68), mat_idx=1, bevel_w=0.03)
        add_box(bm, (sx * 1.03, -0.30, 0.18), (0.09, 3.96, 0.22), mat_idx=0, bevel_w=0.02)
        # Sleek angled rescue crimson diagonal fuselage accent band
        add_box(bm, (sx * 1.05, 0.95, 0.56), (0.05, 1.35, 0.16), mat_idx=0, bevel_w=0.015, rot_deg=(14.0, 0.0, 0.0))

    # 3. Structural A-Pillars, B-Pillars & Upper Cabin Roof Frame (ZERO Center Mullion at X=0!)
    # Panoramic front windshield opening spans X = -0.96..+0.96, Y = -2.36..-1.66, Z = 0.92..1.78!
    for sx in (-1.0, +1.0):
        # Swept forward A-pillars framing the wide panoramic windshield cleanly
        add_strut(bm, Vector((sx * 0.96, -2.34, 0.88)), Vector((sx * 0.86, -1.66, 1.78)), 0.044, 0.038, mat_idx=2, segs=12)
        # Mid B-pillars between cockpit door and aft rescue sliding door (`Y = -0.58 m`)
        add_strut(bm, Vector((sx * 1.00, -0.58, 0.72)), Vector((sx * 0.90, -0.58, 1.78)), 0.048, 0.042, mat_idx=2, segs=12)
        # Rear C-pillars framing aft cabin (`Y = +0.76 m`)
        add_strut(bm, Vector((sx * 0.98, 0.76, 0.72)), Vector((sx * 0.88, 0.76, 1.78)), 0.062, 0.054, mat_idx=1, segs=12)
        # Upper roof edge longerons
        add_strut(bm, Vector((sx * 0.86, -1.66, 1.78)), Vector((sx * 0.88, 1.66, 1.78)), 0.050, 0.050, mat_idx=1, segs=12)
        # Enclosed aft rescue bay flank behind C-pillar (`Y = +0.80 .. +1.76 m`)
        add_box(bm, (sx * 0.94, 1.28, 1.24), (0.14, 0.98, 1.06), mat_idx=1, bevel_w=0.03)
        add_box(bm, (sx * 0.97, 1.28, 0.96), (0.12, 0.98, 0.24), mat_idx=0, bevel_w=0.02)

    # Upper windshield brow header (`Y = -1.66, Z = 1.78`) & cabin ceiling deck (`Y = -1.66 .. +1.72, Z = 1.78`)
    add_box(bm, (0.0, -1.62, 1.79), (1.76, 0.16, 0.10), mat_idx=2, bevel_w=0.025)
    add_box(bm, (0.0, 0.08, 1.78), (1.78, 3.32, 0.12), mat_idx=1, bevel_w=0.03)
    # Rear cabin bulkhead clamshell doors (`Y = +1.74 m`, below tail boom)
    add_box(bm, (0.0, 1.76, 0.92), (1.84, 0.24, 1.68), mat_idx=1, bevel_w=0.06)

    # 4. Recessed Twin-Turbine Intakes (Black Honeycomb Mesh) + Heat-Blued Titanium Exhaust Nozzles!
    for sx in (-1.0, +1.0):
        # Forward intake lip shroud + recessed dark intake mesh screen
        add_box(bm, (sx * 0.44, -0.96, 2.02), (0.42, 0.28, 0.34), mat_idx=2, bevel_w=0.035)
        add_box(bm, (sx * 0.44, -1.09, 2.02), (0.32, 0.04, 0.24), mat_idx=5, bevel_w=0.005)
        # Heat-blued circular twin turbine exhaust pipes at exact `C.HELI_EXHAUST_LOCAL_POS` (`X=+/-0.48, Y=1.38, Z=1.98`)
        add_strut(bm, Vector((sx * 0.44, 0.98, 1.98)), Vector((sx * 0.49, 1.54, 1.98)), 0.14, 0.125, mat_idx=4, segs=18)
        add_strut(bm, Vector((sx * 0.49, 1.50, 1.98)), Vector((sx * 0.50, 1.58, 1.98)), 0.10, 0.10, mat_idx=5, segs=16)

    # 5. Realistic Airbus H145 Rescue Mission Hardware:
    # Starboard electric rescue hoist winch (`+X = 1.14 m`)
    add_strut(bm, Vector((0.88, -0.45, 1.72)), Vector((1.22, -0.45, 1.68)), 0.032, 0.028, mat_idx=3, segs=10)
    add_strut(bm, Vector((1.22, -0.66, 1.64)), Vector((1.22, -0.22, 1.64)), 0.11, 0.11, mat_idx=3, segs=16)
    add_box(bm, (1.22, -0.44, 1.64), (0.24, 0.46, 0.18), mat_idx=0, bevel_w=0.03)
    # Upper & lower cable/wire-strike cutters
    add_box(bm, (0.0, -1.78, 1.96), (0.035, 0.24, 0.26), mat_idx=2, bevel_w=0.004, rot_deg=(28.0, 0.0, 0.0))
    add_box(bm, (0.0, -2.55, -0.26), (0.035, 0.26, 0.24), mat_idx=2, bevel_w=0.004, rot_deg=(-25.0, 0.0, 0.0))
    # Chin FLIR electro-optical gimbal turret + TrakkaBeam searchlight
    add_strut(bm, Vector((0.0, -3.05, 0.16)), Vector((0.0, -3.12, -0.06)), 0.055, 0.045, mat_idx=2, segs=12)
    res_flir = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.145, matrix=Matrix.Translation((0.0, -3.14, -0.14)))
    flir_vs = set(res_flir["verts"])
    for f in bm.faces:
        if all(v in flir_vs for v in f.verts):
            f.material_index = 2
    add_box(bm, (0.0, -3.28, -0.14), (0.10, 0.04, 0.08), mat_idx=7, bevel_w=0.008)
    # Twin pitot tubes on nose cheeks
    for sx in (-1.0, +1.0):
        add_strut(bm, Vector((sx * 0.42, -3.28, 0.50)), Vector((sx * 0.46, -3.62, 0.48)), 0.012, 0.007, mat_idx=3, segs=8)

    # 6. Tapered Airbus H145 Tail Boom (`Y = +1.70 .. +6.75 m`) + Horizontal Stabilizer + Canted Endplates!
    boom_sections = [
        (1.68, _oval_ring(0.68, 0.84, 1.82, 16)),
        (2.85, _oval_ring(0.42, 1.02, 1.66, 16)),
        (4.65, _oval_ring(0.28, 1.15, 1.58, 16)),
        (6.45, _oval_ring(0.20, 1.24, 1.54, 16)),
    ]

    def _boom_mat(c: Vector, _i: int, _j: int) -> int:
        if c.y > 4.2:
            return 0  # High-vis rescue crimson aft boom & Fenestron tail!
        return 0 if c.z < 1.22 else 1

    _add_lofted_shell(bm, boom_sections, _boom_mat, close_front=False, close_back=True)

    # Horizontal stabilizer wing + iconic canted Airbus H145 endplate winglets (`Y = 5.15 m`)
    add_box(bm, (0.0, 5.15, 1.38), (2.42, 0.56, 0.075), mat_idx=0, bevel_w=0.018, rot_deg=(4.0, 0.0, 0.0))
    for sx in (-1.0, +1.0):
        add_box(bm, (sx * 1.22, 5.20, 1.44), (0.06, 0.66, 0.62), mat_idx=1, bevel_w=0.014, rot_deg=(0.0, sx * 8.0, 0.0))

    # 7. Iconic Shrouded Airbus H145 Fenestron Ducted Tail Rotor (`Y = +6.95, Z = 1.50, R = 0.62 m`) + Tall Swept Fin!
    n_seg = 28
    r_in, r_out, half_w = 0.54, 0.72, 0.12
    yc, zc = 6.95, 1.50
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        p00 = Vector((-half_w, yc + r_in * math.cos(a0), zc + r_in * math.sin(a0)))
        p01 = Vector((-half_w, yc + r_out * math.cos(a0), zc + r_out * math.sin(a0)))
        p10 = Vector((+half_w, yc + r_in * math.cos(a0), zc + r_in * math.sin(a0)))
        p11 = Vector((+half_w, yc + r_out * math.cos(a0), zc + r_out * math.sin(a0)))
        q00 = Vector((-half_w, yc + r_in * math.cos(a1), zc + r_in * math.sin(a1)))
        q01 = Vector((-half_w, yc + r_out * math.cos(a1), zc + r_out * math.sin(a1)))
        q10 = Vector((+half_w, yc + r_in * math.cos(a1), zc + r_in * math.sin(a1)))
        q11 = Vector((+half_w, yc + r_out * math.cos(a1), zc + r_out * math.sin(a1)))
        vs = [bm.verts.new(p) for p in (p00, p01, p11, p10, q00, q01, q11, q10)]
        for quad in ((vs[0], vs[1], vs[5], vs[4]), (vs[2], vs[3], vs[7], vs[6]), (vs[1], vs[2], vs[6], vs[5]), (vs[3], vs[0], vs[4], vs[7])):
            f = bm.faces.new(quad)
            f.material_index = 0
    # Tall swept vertical tail fin rising above Fenestron + red anti-collision strobe on top!
    add_box(bm, (0.0, 7.25, 2.55), (0.14, 0.92, 1.25), mat_idx=0, bevel_w=0.035, rot_deg=(-22.0, 0.0, 0.0))
    add_box(bm, (0.0, 7.36, 2.75), (0.15, 0.78, 0.16), mat_idx=1, bevel_w=0.015, rot_deg=(-22.0, 0.0, 0.0))
    add_box(bm, (0.0, 7.48, 3.18), (0.09, 0.12, 0.12), mat_idx=6, bevel_w=0.025)
    # Tail bumper stinger below Fenestron
    add_strut(bm, Vector((0.0, 6.72, 0.92)), Vector((0.0, 7.35, 0.56)), 0.035, 0.022, mat_idx=2, segs=10)

    # 8. Stepped Tubular Steel Landing Skids — Bottom STRICTLY flush at `Z = -1.100 m`!
    skid_r = 0.052
    skid_z = C.HELI_SKID_BOTTOM_LOCAL_Z + skid_r  # -1.10 + 0.052 = -1.048 -> bottom exact -1.100 m!
    for sx in (-1.0, +1.0):
        x_s = sx * 1.18
        # Main longitudinal skid tube (`Y = -2.25 .. +1.65 m`)
        add_strut(bm, Vector((x_s, -2.25, skid_z)), Vector((x_s, 1.65, skid_z)), skid_r, skid_r, mat_idx=3, segs=14)
        # Curved upturned nose ski tip (`Y = -2.25 .. -2.72 m`)
        add_strut(bm, Vector((x_s, -2.25, skid_z)), Vector((x_s, -2.72, skid_z + 0.28)), skid_r, skid_r * 0.85, mat_idx=3, segs=12)
        # Boarding foot step midway up skid strut
        add_box(bm, (sx * 1.16, -0.82, -0.58), (0.18, 1.15, 0.045), mat_idx=2, bevel_w=0.01)
        # Forward & aft arched steel crosstube struts into cabin belly
        add_strut(bm, Vector((x_s, -1.35, skid_z + 0.02)), Vector((sx * 0.72, -1.25, -0.06)), 0.044, 0.044, mat_idx=3, segs=12)
        add_strut(bm, Vector((x_s, 0.92, skid_z + 0.02)), Vector((sx * 0.72, 0.85, -0.06)), 0.044, 0.044, mat_idx=3, segs=12)
    # Cross-brace bars connecting left/right landing struts
    add_strut(bm, Vector((-0.72, -1.25, -0.08)), Vector((0.72, -1.25, -0.08)), 0.042, 0.042, mat_idx=3, segs=10)
    add_strut(bm, Vector((-0.72, 0.85, -0.08)), Vector((0.72, 0.85, -0.08)), 0.042, 0.042, mat_idx=3, segs=10)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_bmesh_obj("H145_Airframe", bm, mats, col, parent=heli_root, smooth=True)


def _build_xray_dorsal_cowling(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    mat_xray: bpy.types.Material,
) -> bpy.types.Object:
    """
    Sculpted Airbus H145 Dorsal Transmission & Twin-Turbine Doghouse Cowling (`Y = -1.05 .. +1.62, Z = 1.78 .. 2.34`).
    Uses local-space hollow Fresnel X-Ray shader so Beat 2 reveals the 12-Sprag Clutch & Seized Turbine cleanly!
    """
    bm = bmesh.new()
    cowl_sections = [
        (-1.12, _oval_ring(0.56, 1.78, 2.08, 16, flat_top=0.04)),
        (-0.55, _oval_ring(0.76, 1.78, 2.34, 16, flat_top=0.06)),
        (0.55, _oval_ring(0.74, 1.78, 2.32, 16, flat_top=0.06)),
        (1.62, _oval_ring(0.54, 1.78, 2.12, 16, flat_top=0.04)),
    ]
    _add_lofted_shell(bm, cowl_sections, lambda _c, _i, _j: 0, close_front=True, close_back=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_bmesh_obj("H145_DorsalCowling_XRay", bm, [mat_xray], col, parent=heli_root, smooth=True)


def _build_glazing(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> list[bpy.types.Object]:
    """
    Separate Front Windshield Glass (animated fly-through camera-ray fade via `C.windshield_opacity_at`)
    + Side Door / Chin Windows (always subtle grazing sky glass with Shadow-Ray Bypass!).
    """
    mat_front = M.make_cockpit_glass_mat("Mat_H145_Windshield_FlyThrough", keyframe_flythrough=True, total_frames=total_frames)
    mat_side = M.make_cockpit_glass_mat("Mat_H145_SideGlass", keyframe_flythrough=False, total_frames=total_frames)

    # Curved seamless panoramic front windshield spanning between A-pillars (ZERO center bar!)
    bm_f = bmesh.new()
    n_u, n_v = 10, 4
    grid: list[list[bmesh.types.BMVert]] = []
    for iv in range(n_v + 1):
        tv = iv / float(n_v)
        y_base = C.lerp(-2.34, -1.66, tv)
        z_val = C.lerp(0.90, 1.78, tv)
        w_half = C.lerp(0.95, 0.85, tv)
        row: list[bmesh.types.BMVert] = []
        for iu in range(n_u + 1):
            tu = (iu / float(n_u)) * 2.0 - 1.0  # -1..+1
            x_val = tu * w_half
            # Subtle aerodynamic forward curvature at center
            y_curve = y_base - 0.14 * (1.0 - tu * tu) * (1.0 - 0.55 * tv)
            row.append(bm_f.verts.new((x_val, y_curve, z_val)))
        grid.append(row)
    for iv in range(n_v):
        for iu in range(n_u):
            bm_f.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    front_glass = new_bmesh_obj("H145_FrontWindshield", bm_f, [mat_front], col, parent=heli_root, smooth=True, no_shadow=True)

    # Side cockpit & cabin door windows (left & right)
    bm_s = bmesh.new()
    for sx in (-1.0, +1.0):
        # Forward cockpit door window (`Y = -2.02..-0.60, Z = 0.78..1.72`)
        v0 = bm_s.verts.new((sx * 0.96, -2.18, 0.82))
        v1 = bm_s.verts.new((sx * 0.98, -0.60, 0.78))
        v2 = bm_s.verts.new((sx * 0.89, -0.60, 1.74))
        v3 = bm_s.verts.new((sx * 0.86, -1.66, 1.74))
        bm_s.faces.new((v0, v1, v2, v3) if sx > 0 else (v3, v2, v1, v0))
        # Aft rescue sliding door window (`Y = -0.55..+0.74, Z = 0.78..1.74`)
        w0 = bm_s.verts.new((sx * 0.98, -0.54, 0.78))
        w1 = bm_s.verts.new((sx * 0.97, 0.74, 0.78))
        w2 = bm_s.verts.new((sx * 0.88, 0.74, 1.74))
        w3 = bm_s.verts.new((sx * 0.89, -0.54, 1.74))
        bm_s.faces.new((w0, w1, w2, w3) if sx > 0 else (w3, w2, w1, w0))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    side_glass = new_bmesh_obj("H145_SideWindows", bm_s, [mat_side], col, parent=heli_root, smooth=False, no_shadow=True)
    return [front_glass, side_glass]


def _build_articulated_rotor_and_fenestron(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, Any]:
    """
    Full-Scale `10.90 m` Articulated 4-Blade Bearingless Main Rotor + Swashplate + Pitch Links +
    Dynamic Aerodynamic Blade Pitch & `+4.4 deg` Coning Flex + 8-Blade Fenestron Tail Rotor!
    """
    # 1. Main Rotor Mast, Swashplate & Hub Spinner
    hub_root = bpy.data.objects.new("H145_MainRotorHub", None)
    hub_root.parent = heli_root
    hub_root.location = Vector(C.HELI_ROTOR_HUB_LOCAL_POS)
    link_obj(hub_root, col)

    bm_hub = bmesh.new()
    # Mast shaft down into clutch (`Z = -0.52 .. +0.16`)
    add_strut(bm_hub, Vector((0.0, 0.0, -0.52)), Vector((0.0, 0.0, 0.16)), 0.095, 0.088, mat_idx=0, segs=18)
    # Lower & upper articulated swashplate rings
    add_strut(bm_hub, Vector((0.0, 0.0, -0.26)), Vector((0.0, 0.0, -0.19)), 0.24, 0.24, mat_idx=1, segs=24)
    add_strut(bm_hub, Vector((0.0, 0.0, -0.17)), Vector((0.0, 0.0, -0.10)), 0.22, 0.22, mat_idx=0, segs=24)
    # Top aerodynamic hub cap dome + 4 pitch-change links + elastomeric yoke arms
    add_strut(bm_hub, Vector((0.0, 0.0, 0.02)), Vector((0.0, 0.0, 0.22)), 0.28, 0.14, mat_idx=2, segs=20)
    for i in range(4):
        ang = i * 0.5 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        add_strut(bm_hub, Vector((ca * 0.18, sa * 0.18, -0.12)), Vector((ca * 0.36, sa * 0.36, 0.05)), 0.022, 0.022, mat_idx=0, segs=8)
        add_strut(bm_hub, Vector((ca * 0.16, sa * 0.16, 0.04)), Vector((ca * 0.62, sa * 0.62, 0.04)), 0.055, 0.045, mat_idx=1, segs=10)
    new_bmesh_obj("H145_RotorHubMesh", bm_hub, [mats["steel"], mats["graphite"], mats["red"]], col, parent=hub_root, smooth=True)

    # 2. Four Individual Articulated Composite Rotor Blades (`R = 5.45 m`, pitching + upward coning flex!)
    blade_pivots: list[bpy.types.Object] = []
    for i in range(4):
        ang = i * 0.5 * math.pi
        piv = bpy.data.objects.new(f"H145_BladePivot_{i}", None)
        piv.parent = hub_root
        piv.location = Vector((math.cos(ang) * 0.54, math.sin(ang) * 0.54, 0.04))
        piv.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
        link_obj(piv, col)

        # Sub-pivot for local pitch (X) + upward coning flap (Y = -coning_deg lifts +X tip UP!)
        b_ctrl = bpy.data.objects.new(f"H145_BladeCtrl_{i}", None)
        b_ctrl.parent = piv
        link_obj(b_ctrl, col)
        blade_pivots.append(b_ctrl)

        bm_b = bmesh.new()
        blade_len = C.HELI_ROTOR_RADIUS - 0.54  # 4.91 m airfoil span
        # Tapered airfoil chord (`0.30 m` root -> `0.26 m` swept tip), dark composite + rescue tip stripes
        add_box(bm_b, (blade_len * 0.44, 0.0, 0.0), (blade_len * 0.88, 0.29, 0.036), mat_idx=0, bevel_w=0.012)
        add_box(bm_b, (blade_len * 0.91, 0.0, 0.0), (blade_len * 0.06, 0.27, 0.032), mat_idx=1, bevel_w=0.008)
        add_box(bm_b, (blade_len * 0.97, 0.0, 0.0), (blade_len * 0.06, 0.24, 0.028), mat_idx=2, bevel_w=0.008)
        new_bmesh_obj(
            f"H145_Blade_{i}",
            bm_b,
            [mats["graphite"], mats["white"], mats["red"]],
            col,
            parent=b_ctrl,
            smooth=True,
        )

    # 3. Subtle Camera-Ray Radial Rotor Motion-Blur Disc (`visible_shadow = False`, zero dark shadow!)
    bm_disc = bmesh.new()
    bmesh.ops.create_cone(
        bm_disc, cap_ends=True, cap_tris=False, segments=48,
        radius1=C.HELI_ROTOR_RADIUS, radius2=C.HELI_ROTOR_RADIUS, depth=0.012,
        matrix=Matrix.Translation((0.0, 0.0, 0.09)),
    )
    blur_disc = new_bmesh_obj("H145_RotorBlurDisc", bm_disc, [_make_rotor_blur_disc_mat()], col, parent=hub_root, smooth=True, no_shadow=True)

    # 4. 8-Blade Shrouded Fenestron Tail Rotor (`Y = +6.95, Z = 1.50`)
    fen_root = bpy.data.objects.new("H145_FenestronRotor", None)
    fen_root.parent = heli_root
    fen_root.location = Vector((0.0, 6.95, 1.50))
    link_obj(fen_root, col)
    bm_fen = bmesh.new()
    add_strut(bm_fen, Vector((-0.10, 0.0, 0.0)), Vector((0.10, 0.0, 0.0)), 0.14, 0.14, mat_idx=0, segs=16)
    for k in range(8):
        a = k * (2.0 * math.pi / 8.0) + (0.08 if k % 2 else 0.0)  # Authentic asymmetric acoustic Fenestron spacing!
        y_b = math.cos(a) * 0.32
        z_b = math.sin(a) * 0.32
        add_box(bm_fen, (0.0, y_b, z_b), (0.06, 0.38, 0.075), mat_idx=1, bevel_w=0.006, rot_deg=(math.degrees(a), 0.0, 0.0))
    new_bmesh_obj("H145_FenestronBlades", bm_fen, [mats["steel"], mats["graphite"]], col, parent=fen_root, smooth=True)

    # Keyframe rotor azimuth, Fenestron spin, dynamic blade pitch & `+4.4 deg` flare coning flex!
    kfs = sorted(set(range(1, total_frames + 1, 5)) | set(range(1448, 1740, 3)) | {1, total_frames})
    for f in kfs:
        ang = C.rotor_angle_rad_at(float(f))
        hub_root.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
        hub_root.keyframe_insert("rotation_euler", frame=f)

        fen_root.rotation_euler = Euler((ang * 4.8, 0.0, 0.0), "XYZ")
        fen_root.keyframe_insert("rotation_euler", frame=f)

        pitch_r = math.radians(C.blade_pitch_deg_at(float(f)))
        cone_r = -math.radians(C.blade_coning_deg_at(float(f)))  # Negative Y rot lifts +X blade tips UP!
        for b_ctrl in blade_pivots:
            b_ctrl.rotation_euler = Euler((pitch_r, cone_r, 0.0), "XYZ")
            b_ctrl.keyframe_insert("rotation_euler", frame=f)

    # Fade blur disc off once landed and spooling down (`f > 1710`)
    for f in (1, 1705, 1710, total_frames):
        hide = f >= 1710
        blur_disc.hide_render = hide
        blur_disc.hide_viewport = hide
        blur_disc.keyframe_insert("hide_render", frame=f)
        blur_disc.keyframe_insert("hide_viewport", frame=f)

    return {"hub": hub_root, "fenestron": fen_root, "blades": blade_pivots, "blur_disc": blur_disc}


def animate_heli_root(heli_root: bpy.types.Object, total_frames: int = C.TOTAL_FRAMES) -> None:
    """
    Apply unified 1:1 1800-frame world-space flight trajectory to `Heli_Root` AFTER all children
    (airframe, clutch, interior cockpit, pilots, lights, turbine FX) have been parented in local space!
    """
    kfs = sorted(
        set(range(1, total_frames + 1, 5))
        | set(range(15, 105, 2))
        | set(range(1448, 1720, 2))
        | {1, 570, 571, 960, 961, 1290, 1291, 1450, 1451, 1580, 1685, 1700, total_frames}
    )
    for f in kfs:
        pos, rot = C.heli_pose_at(float(f))
        heli_root.location = Vector(pos)
        heli_root.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
        heli_root.keyframe_insert("location", frame=f)
        heli_root.keyframe_insert("rotation_euler", frame=f)

    ad = heli_root.animation_data
    if ad and ad.action:
        cut_prev = {cf - 1 for cf in C.HARD_CUT_FRAMES}
        for fc in C.iter_action_fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in cut_prev else "LINEAR"


def build_h145_fuselage(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Create World-Identity `Heli_Root` + full 1:1 Hollow-Cabin Airbus H145 Rescue Airframe & Rotor."""
    heli_root = bpy.data.objects.new("Heli_Root", None)
    heli_root.location = Vector((0.0, 0.0, 0.0))
    heli_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    link_obj(heli_root, col)

    # Weathered Satin/Matte Airbus H145 Rescue Paint Palette (ZERO cartoon shiny plastic!)
    mat_red = M.make_weathered_aircraft_paint(
        "Mat_H145_RescueCrimson", (0.56, 0.042, 0.040), (0.28, 0.025, 0.024),
        rough_lo=0.28, rough_hi=0.48, metallic=0.10, coat=0.20, bump_str=0.035,
    )
    mat_white = M.make_weathered_aircraft_paint(
        "Mat_H145_OffWhite", (0.76, 0.78, 0.80), (0.52, 0.54, 0.56),
        rough_lo=0.30, rough_hi=0.52, metallic=0.06, coat=0.18, bump_str=0.032,
    )
    mat_graphite = M.make_weathered_aircraft_paint(
        "Mat_H145_AntiGlareGraphite", (0.042, 0.046, 0.052), (0.022, 0.024, 0.028),
        rough_lo=0.55, rough_hi=0.76, metallic=0.22, coat=0.04, bump_str=0.04,
    )
    mat_steel = M.make_pbr("Mat_H145_BrushedSteel", (0.38, 0.42, 0.46), metallic=0.88, roughness=0.28)
    mat_exhaust = M.make_pbr("Mat_H145_HeatBluedExhaust", (0.26, 0.24, 0.32), metallic=0.92, roughness=0.26)
    mat_mesh = M.make_pbr("Mat_H145_IntakeMesh", (0.015, 0.018, 0.022), metallic=0.35, roughness=0.72)
    mat_beacon = M.make_pbr("Mat_H145_TailBeacon", (0.95, 0.08, 0.05), roughness=0.18, emit_rgb=(1.0, 0.10, 0.04), emit_str=1.80)
    mat_lamp = M.make_pbr("Mat_H145_Searchlight", (0.98, 0.94, 0.84), roughness=0.12, emit_rgb=(1.0, 0.95, 0.82), emit_str=1.65)

    xray_vals: list[Any] = []
    mat_xray = M.make_xray_cowling_mat("Mat_H145_DorsalXRay", (0.56, 0.042, 0.040), xray_vals, heli_root)

    airframe = _build_main_airframe(
        heli_root, col,
        [mat_red, mat_white, mat_graphite, mat_steel, mat_exhaust, mat_mesh, mat_beacon, mat_lamp],
    )
    dorsal_cowl = _build_xray_dorsal_cowling(heli_root, col, mat_xray)
    glass_objs = _build_glazing(heli_root, col, total_frames)
    rotor = _build_articulated_rotor_and_fenestron(
        heli_root, col,
        {"red": mat_red, "white": mat_white, "graphite": mat_graphite, "steel": mat_steel},
        total_frames,
    )

    # Keyframe Beat 2 local-space X-ray cowling fade (`f=248..570`)
    xkfs = sorted(set(range(238, 315, 4)) | set(range(540, 575, 4)) | {1, 240, 305, 540, 570, total_frames})
    for f in xkfs:
        xv = float(C.cowling_xray_t(float(f)))
        for vn in xray_vals:
            vn.outputs["Value"].default_value = xv
            vn.outputs["Value"].keyframe_insert("default_value", frame=f)

    return {
        "heli_root": heli_root,
        "airframe": airframe,
        "dorsal_cowl": dorsal_cowl,
        "glass": glass_objs,
        "rotor": rotor,
    }
