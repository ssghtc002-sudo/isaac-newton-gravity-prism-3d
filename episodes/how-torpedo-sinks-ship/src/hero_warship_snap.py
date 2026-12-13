"""hero_warship_snap.py — Jagged Torn Steel Plates, Twisted I-Beam Girders & Charred Debris (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C


def add_box(bm: Any, loc: tuple[float, float, float], dims: tuple[float, float, float], rot_y: float = 0.0, rot_x: float = 0.0) -> None:
    mat = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X") @ Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_torn_plate(
    bm: Any, loc: tuple[float, float, float], length: float, height: float, thick: float,
    rot_y: float, rot_x: float, seed: int, hot_rim_idx: int = -1,
) -> None:
    """Build bent jagged torn steel hull plate shard; optionally tag ONLY one razor-thin sheared rim edge."""
    xf = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
    nx, nz = 5, 5
    g0, g1 = [], []
    for ix in range(nx + 1):
        u = ix / float(nx)
        row0, row1 = [], []
        for iz in range(nz + 1):
            v = iz / float(nz)
            jag_x = 0.24 * length * math.sin(v * 7.2 + seed * 1.7) * (1.0 if ix in (0, nx) else 0.28)
            jag_z = 0.16 * height * math.cos(u * 6.5 + seed * 2.3) * (1.0 if iz in (0, nz) else 0.22)
            crimp = 0.08 * length * math.sin(u * 5.2 + v * 4.7 + seed * 1.3)
            bend_y = 0.24 * length * ((u - 0.5) ** 2) * (1.0 if seed % 2 == 0 else -1.0) + crimp
            px = (u - 0.5) * length + jag_x
            pz = (v - 0.5) * height + jag_z
            row0.append(bm.verts.new(xf @ Vector((px, bend_y - 0.5 * thick, pz))))
            row1.append(bm.verts.new(xf @ Vector((px, bend_y + 0.5 * thick, pz))))
        g0.append(row0)
        g1.append(row1)
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((g0[ix][iz], g0[ix + 1][iz], g0[ix + 1][iz + 1], g0[ix][iz + 1])).material_index = 0
            bm.faces.new((g1[ix][iz + 1], g1[ix + 1][iz + 1], g1[ix + 1][iz], g1[ix][iz])).material_index = 0
    for ix in range(nx):
        for iz, flip in ((0, False), (nz, True)):
            vs = (g0[ix][iz], g1[ix][iz], g1[ix + 1][iz], g0[ix + 1][iz])
            bm.faces.new(tuple(reversed(vs)) if flip else vs).material_index = 0
    for iz in range(nz):
        for ix, flip, is_hot in ((0, True, hot_rim_idx == 1), (nx, False, False)):
            vs = (g0[ix][iz], g0[ix][iz + 1], g1[ix][iz + 1], g1[ix][iz])
            f = bm.faces.new(tuple(reversed(vs)) if flip else vs)
            f.material_index = 1 if is_hot else 0


def _add_twisted_ibeam(
    bm: Any, loc: tuple[float, float, float], length: float, width: float, height: float,
    rot_y: float, rot_x: float, twist_rad: float = 0.22,
) -> None:
    """Build true flanged steel I-beam girder chunk (top/bottom flanges + web) with torsional twist."""
    xf = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
    fl_t, web_t = height * 0.22, width * 0.24
    for part_loc, part_dims in (
        ((0.0, 0.0,  0.5 * (height - fl_t)), (length, width, fl_t)),
        ((0.0, 0.0, -0.5 * (height - fl_t)), (length, width, fl_t)),
        ((0.0, 0.0,  0.0),                   (length, web_t, height - 1.8 * fl_t)),
    ):
        m = xf @ Matrix.Translation(part_loc) @ Matrix.Rotation(twist_rad, 4, "X") @ Matrix.Diagonal((*part_dims, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def create_bmesh_obj(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any, edge_split: bool = False) -> Any:
    """Create smooth mesh with bmesh sharp edges + WeightedNormal (ZERO EDGE_SPLIT to prevent motion-blur explosions!)."""
    if edge_split:
        ang_lim = math.radians(32.0)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang_lim:
                e.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    if edge_split:
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    return obj


def buckle_fracture_seam(bm: Any, sign_x: float) -> None:
    """Deform hull vertices near X=0 into a violently jagged torn steel fracture edge all the way up through deckline."""
    for v in bm.verts:
        ax = abs(v.co.x)
        if ax < 5.4:
            w = (1.0 - ax / 5.4) ** 1.45
            jag_x = sign_x * w * (
                1.75 * math.sin(v.co.z * 0.62 + v.co.y * 0.38)
                + 0.95 * math.cos(v.co.z * 1.38 - v.co.y * 0.72)
                + 0.45 * math.sin(v.co.z * 2.45 + 0.6)
            )
            buckle_y = w * 0.92 * math.sin(v.co.z * 0.85 + 0.4) * (1.0 if v.co.y >= 0.0 else -1.0)
            buckle_z = -w * 0.65 * (0.45 + 0.55 * math.cos(v.co.y * 0.55))
            v.co.x += jag_x
            v.co.y += buckle_y
            v.co.z += buckle_z


def build_fracture_bulkhead_and_girders(
    prefix: str, sign_x: float, mats: dict[str, Any], col: Any, parent: Any,
) -> list[Any]:
    """Build recessed dark bulkheads, asymmetric jagged naval steel plating & cold-sheared twisted I-beams (zero bat-wings / zero molten tips!)."""
    bm_blk = bmesh.new()
    add_box(bm_blk, (sign_x * 1.45, 0.0, 2.5), (0.35, 8.2, 4.0))
    add_box(bm_blk, (sign_x * 1.65, 0.0, 8.4), (0.35, 13.6, 8.2))

    # Distinct asymmetric torn hull plating arrays for Bow (+1) vs Stern (-1) — ZERO mirrored bat-wings!
    bm_flap_red = bmesh.new()
    if sign_x > 0.0:
        red_flaps = (
            (-3.4, 1.4, 2.2, 1.5,  14.0, -10.0), (-4.8, 3.2, 1.9, 1.8, -12.0,   8.0),
            (-5.8, 5.1, 2.4, 1.6,  11.0, -15.0), ( 4.1, 2.2, 2.0, 1.7, -14.0,   9.0),
            ( 5.4, 4.6, 2.2, 1.5,  13.0,  11.0), (-1.8, 0.9, 2.3, 0.9,   9.0,   7.0),
        )
    else:
        red_flaps = (
            (-4.2, 1.9, 2.5, 1.7, -15.0,  11.0), (-5.5, 4.0, 1.8, 1.5,  16.0, -12.0),
            (-6.2, 5.8, 2.1, 1.4, -10.0,   9.0), ( 3.6, 1.6, 2.2, 1.5,  12.0,  -8.0),
            ( 5.0, 3.9, 1.9, 1.8, -16.0,  13.0), ( 1.6, 1.1, 2.4, 0.8, -11.0,  -6.0),
        )
    seed_off = 1 if sign_x > 0.0 else 37
    for idx, (fy, fz, fl, fh, ry, rx) in enumerate(red_flaps):
        _add_torn_plate(bm_flap_red, (sign_x * (-0.38 + 0.18 * fl), fy, fz), fl, fh, 0.13, math.radians(ry * sign_x), math.radians(rx), idx + seed_off, hot_rim_idx=1)

    bm_flap_grey = bmesh.new()
    if sign_x > 0.0:
        grey_flaps = (
            (-6.9,  7.6, 2.4, 1.9, -15.0,  11.0), (-7.2, 10.2, 2.1, 2.1,  17.0,  -9.0),
            (-6.8, 12.8, 2.6, 1.8, -12.0,  14.0), ( 6.8,  8.4, 2.2, 2.0,  14.0,  10.0),
            ( 6.4, 11.6, 2.4, 1.9, -16.0, -11.0), (-2.4, 12.2, 2.5, 1.7,  13.0, -10.0),
            ( 2.8, 13.8, 2.3, 1.8, -14.0,  12.0),
        )
    else:
        grey_flaps = (
            (-7.1,  8.4, 2.2, 2.0,  16.0, -10.0), (-6.9, 11.1, 2.6, 1.9, -14.0,  12.0),
            (-6.4, 14.0, 2.0, 2.1,  13.0, -13.0), ( 7.0,  7.8, 2.4, 1.8, -13.0,  11.0),
            ( 6.6, 10.6, 2.1, 2.2,  15.0,  -9.0), ( 0.8, 11.8, 2.7, 1.6, -12.0,   9.0),
            (-3.4, 14.2, 2.2, 1.9,  15.0, -11.0),
        )
    for idx, (fy, fz, fl, fh, ry, rx) in enumerate(grey_flaps):
        _add_torn_plate(bm_flap_grey, (sign_x * (-0.34 + 0.16 * fl), fy, fz), fl, fh, 0.15, math.radians(ry * sign_x), math.radians(rx), idx + seed_off + 11, hot_rim_idx=1)

    # 14 snapped twisted flanged steel I-beam girders with cold sheared steel tips (ZERO underwater molten-orange!)
    bm_gird = bmesh.new()
    bm_cold = bmesh.new()
    girder_specs = (
        (-3.6, 1.8, 2.8,  15.0,  -9.0), (-2.1, 2.4, 3.2, -12.0,   8.0),
        (-0.8, 1.9, 3.5,  11.0,  12.0), (-1.4, 3.3, 2.9, -18.0, -10.0),
        ( 0.4, 2.6, 3.6,  14.0,   6.0), ( 1.8, 2.1, 3.1, -13.0,  -8.0),
        ( 3.1, 3.0, 2.7,  17.0,  11.0), (-5.2, 5.8, 2.8, -16.0,   9.0),
        (-2.2, 7.2, 3.2,  12.0, -13.0), ( 2.5, 6.6, 3.0, -14.0,   8.0),
        (-5.8, 9.4, 3.0,  18.0, -10.0), (-2.8, 10.8, 3.3, -15.0,  11.0),
        ( 0.9, 11.6, 3.4,  16.0,  -7.0), ( 3.8, 11.9, 3.0,  14.0, -10.0),
    )
    for idx, (gy, gz, gl, ry_deg, rx_deg) in enumerate(girder_specs):
        # Asymmetric offset between Bow and Stern girders
        gy_a = gy + (0.45 * math.sin(idx * 2.1) if sign_x < 0.0 else 0.0)
        gl_a = gl * (0.92 + 0.16 * ((idx % 3) / 2.0))
        ry, rx = math.radians(ry_deg * sign_x), math.radians(rx_deg)
        cx = sign_x * (0.42 - 0.40 * gl_a)
        _add_twisted_ibeam(bm_gird, (cx, gy_a, gz), gl_a, 0.42, 0.48, ry, rx, twist_rad=0.24 * (1 if idx % 2 == 0 else -1))
        tip_x = sign_x * (0.42 - 0.88 * gl_a)
        add_box(bm_cold, (tip_x, gy_a, gz), (0.10, 0.40, 0.46), ry, rx)

    red_char = mats.get("hull_red_charred", mats["hull_red_antifoul"])
    cold_edge = mats.get("fracture_hot", mats["torpedo_cut"])
    return [
        create_bmesh_obj(f"{prefix}_Fracture_Bulkhead", bm_blk, [mats["keel_steel"]], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_TornPlates_Red", bm_flap_red, [red_char, cold_edge], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_TornPlates_Grey", bm_flap_grey, [mats["hull_grey"], cold_edge], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_Snapped_Girders", bm_gird, [mats["keel_steel"]], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_Snapped_ColdEdges", bm_cold, [cold_edge], col, parent, edge_split=True),
    ]


def build_fracture_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Create 16 charred torn steel shards & twisted I-beam chunks tumbling out of snapped underwater keel chasm."""
    snap_f = int(C.EV["keel_snap"])
    specs = (
        (-1.0, -5.2, -12.6, -3.8, -5.6, -2.0, (2.2, 0.13, 1.4), ( 1.8, -2.6,  1.2), "hull_red_charred", "plate"),
        ( 1.2, -4.6, -12.0,  4.2, -5.2, -1.8, (2.0, 0.13, 1.3), (-2.1,  2.4, -1.5), "hull_red_charred", "plate"),
        (-0.5, -6.0, -10.4, -3.0, -6.2, -3.2, (2.7, 0.42, 0.48), ( 1.5,  2.2, -1.8), "keel_steel",      "ibeam"),
        ( 0.7, -5.4, -10.8,  3.2, -6.0, -3.6, (2.1, 0.13, 1.4), (-1.9, -1.7,  2.1), "keel_steel",      "plate"),
        ( 0.0, -3.8, -13.2,  0.6, -5.8, -4.8, (2.6, 0.44, 0.50), ( 2.5, -1.9,  1.1), "keel_steel",      "ibeam"),
        (-1.6, -4.2,  -8.4, -4.6, -5.4, -2.8, (1.9, 0.14, 1.2), (-1.4,  2.8, -1.6), "hull_grey",       "plate"),
        ( 1.7, -4.8,  -7.6,  4.8, -5.0, -2.4, (2.0, 0.14, 1.1), ( 2.2,  1.6, -2.0), "hull_grey",       "plate"),
        (-0.8, -6.4, -13.4, -2.6, -6.6, -4.4, (1.7, 0.13, 1.0), (-2.6,  1.8,  1.4), "keel_steel",      "plate"),
        ( 0.9, -6.0, -13.0,  2.8, -6.4, -4.6, (2.0, 0.36, 0.44), ( 2.1, -2.3, -1.2), "keel_steel",      "ibeam"),
        (-2.2, -4.6, -11.2, -5.2, -4.8, -2.4, (1.9, 0.13, 1.1), ( 1.3,  2.9,  1.7), "hull_red_charred", "plate"),
        ( 2.1, -5.0, -11.6,  5.0, -4.6, -2.8, (1.8, 0.13, 1.1), (-2.3, -2.1,  1.5), "hull_red_charred", "plate"),
        ( 0.2, -5.0,  -9.6, -0.9, -5.6, -3.8, (2.4, 0.38, 0.46), ( 2.8,  1.4, -2.2), "keel_steel",      "ibeam"),
        (-1.4, -5.6,  -6.4, -3.4, -6.0, -2.2, (1.7, 0.14, 1.1), (-1.8,  2.2, -1.9), "hull_grey",       "plate"),
        ( 1.5, -5.4,  -6.0,  3.6, -5.8, -2.1, (1.8, 0.14, 1.0), ( 2.0, -1.6,  2.3), "hull_grey",       "plate"),
        (-0.4, -6.2,  -4.8, -2.2, -6.2, -1.9, (2.2, 0.40, 0.48), (-1.6,  2.5,  1.8), "keel_steel",      "ibeam"),
        ( 0.6, -5.8,  -5.2,  2.5, -6.0, -2.0, (1.9, 0.14, 1.2), ( 1.9, -2.0, -1.7), "hull_grey",       "plate"),
    )
    debris: list[Any] = []
    cold_edge = mats.get("fracture_hot", mats["torpedo_cut"])
    kfs = sorted(set(range(snap_f, C.TOTAL_FRAMES + 1, 8)) | {snap_f, 1740, 1840, C.TOTAL_FRAMES})
    for idx, (x0, y0, z0, vx, vy, vz, dims, omega, mkey, kind) in enumerate(specs):
        bm = bmesh.new()
        mat_main = mats.get(mkey, mats["keel_steel"])
        if kind == "ibeam":
            _add_twisted_ibeam(bm, (0.0, 0.0, 0.0), dims[0], dims[1], dims[2], 0.0, 0.0, twist_rad=0.32)
            mat_list = [mat_main]
        else:
            _add_torn_plate(bm, (0.0, 0.0, 0.0), dims[0], dims[2], dims[1], 0.0, 0.0, idx + 21, hot_rim_idx=1)
            mat_list = [mat_main, cold_edge]
        obj = create_bmesh_obj(f"Keel_Snap_Debris_{idx}", bm, mat_list, col, None, edge_split=True)
        SA.keyframe_visibility(obj, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in kfs:
            dt = (fi - snap_f) / float(C.FPS)
            drag = 1.0 - math.exp(-1.15 * dt)
            obj.location = Vector((x0 + vx * drag * 1.45, y0 + vy * drag * 1.25, z0 + vz * dt - 2.6 * (dt ** 1.42)))
            obj.rotation_euler = Euler((omega[0] * dt, omega[1] * dt, omega[2] * dt), "XYZ")
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)
        debris.append(obj)
    return debris
