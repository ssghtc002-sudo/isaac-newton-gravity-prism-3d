"""hero_chainmail_breach.py — Clean Strained Hero Tori (1..739), 4 Curved C-Shaped Snapped Halves & Dark Steel Rivets (740..852) (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import chainmail_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def ring_center_and_tilt(row: int, col_i: int) -> tuple[Vector, float, float]:
    """Return `(world_center, tilt_y_rad, surface_yaw_rad)` for European 4-in-1 ring `(row, col_i)`."""
    y = (col_i + (0.5 if (row & 1) else 0.0)) * C.RING_PITCH_Y
    z = row * C.RING_PITCH_Z
    x = C.torso_surface_x(y)
    tilt_rad = math.radians(C.RING_TILT_DEG if (row % 2 == 0) else -C.RING_TILT_DEG)
    surf_yaw = math.atan2(y, max(0.05, C.TORSO_CURVE_R - x))
    return Vector((x, y, z)), tilt_rad, surf_yaw


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_rivet_pin_mesh(name: str, mat: Any, col: Any, parent: Any) -> Any:
    """Sculpt a domed-head dark forged steel rivet pin with tapered sheared shank."""
    bm = bmesh.new()
    n_seg, r = 14, C.RING_WIRE_R
    prof = (
        (-1.85 * r, 0.70 * r), (-1.58 * r, 0.82 * r), (0.40 * r, 0.84 * r),
        (0.55 * r, 1.30 * r), (1.05 * r, 1.22 * r), (1.45 * r, 0.86 * r), (1.68 * r, 0.34 * r),
    )
    rings = [
        [bm.verts.new((px, rad * math.cos(2.0 * math.pi * s / n_seg), rad * math.sin(2.0 * math.pi * s / n_seg))) for s in range(n_seg)]
        for px, rad in prof
    ]
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = False
    bm.faces.new(rings[-1]).smooth = True
    return _finish_mesh(name, bm, [mat], col, parent)


def _build_intact_strained_ring(
    name: str, row: int, col_i: int, col: Any, mats: dict[str, Any], mail_root: Any,
) -> tuple[Any, Matrix]:
    """Build 100% closed continuous riveted steel torus (f=1..739) with smooth oval strain (ZERO pretzel kink!)."""
    ctr, tilt_y, surf_yaw = ring_center_and_tilt(row, col_i)
    R, r = C.RING_MAJ_R, C.RING_WIRE_R
    rot = Matrix.Rotation(surf_yaw, 4, "Z") @ Matrix.Rotation(tilt_y, 4, "Y")
    xf = Matrix.Translation(ctr) @ rot

    n_maj, n_min = 44, 16
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        ang_d = min(abs(th), abs(2.0 * math.pi - th))
        lug = math.exp(-((ang_d / 0.34) ** 2))
        cy, cz = R * math.cos(th), R * math.sin(th)
        ny, nz = math.cos(th), math.sin(th)
        loop = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rx = r * (1.0 - 0.16 * lug) * math.sin(ph)
            rr = r * (1.0 + 0.38 * lug) * math.cos(ph)
            loop.append(bm.verts.new(Vector((rx, cy + rr * ny, cz + rr * nz))))
        rings.append(loop)
    for i in range(n_maj):
        r0, r1 = rings[i], rings[(i + 1) % n_maj]
        for j in range(n_min):
            jn = (j + 1) % n_min
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = True

    # Domed steel rivet boss flush on the closed lap joint (same dark steel material!)
    pin_res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12, radius1=r * 0.72, radius2=r * 0.72, depth=r * 2.65,
    )
    pv = set(pin_res["verts"])
    pin_rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for v in pin_res["verts"]:
        v.co = (pin_rot @ v.co) + Vector((0.0, R, 0.0))
    for f in bm.faces:
        if all(v in pv for v in f.verts):
            f.smooth = True

    ring_obj = _finish_mesh(name, bm, [mats["mail_hero_two"]], col, mail_root)
    ring_obj.matrix_basis = xf

    # Pure RIGID inward bow (<=4.2mm) & slight hinge tilt — 100% constant circular steel ring (ZERO oval rubber stretch!)
    ring_obj.shape_key_add(name="Basis")
    sk = ring_obj.shape_key_add(name="PryOpen")
    hinge_m = Matrix.Rotation(math.radians(8.5 if row == 0 else -8.5), 3, "Y")
    for idx_v, v in enumerate(ring_obj.data.vertices):
        sk.data[idx_v].co = (hinge_m @ v.co) + Vector((0.0042, 0.0, 0.0))
    for f in (1, 584, 630, 695, 738, 740, C.TOTAL_FRAMES):
        sk.value = C.rings_pry_open_progress(f)
        sk.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(ring_obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(ring_obj, windows=[(1, 739)], total_frames=C.TOTAL_FRAMES)
    return ring_obj, xf


def _build_curved_c_half(
    name: str, arc_deg: float, start_deg: float, col: Any, mats: dict[str, Any], mail_root: Any,
    body_mat_key: str = "hero_snap_body",
) -> Any:
    """Build authentic curved `175-190 deg` circular C-arc with razor-thin (`0.34mm < 0.5mm`) glowing sheared end faces."""
    R, r = C.RING_MAJ_R, C.RING_WIRE_R
    n_mid, n_min = 24, 14
    th0, th1 = math.radians(start_deg), math.radians(start_deg + arc_deg)
    # Ultra-thin 0.018 (~0.34mm) sheared bevel rims strictly at the two fracture ends; 96.4% of arc uses cooling body mat!
    u_steps = [0.0, 0.018] + [C.lerp(0.018, 0.982, k / n_mid) for k in range(1, n_mid)] + [0.982, 1.0]
    n_maj = len(u_steps) - 1
    bm = bmesh.new()
    ly_heat = bm.verts.layers.float.new("tip_heat")
    rings: list[list[Any]] = []
    for i, u in enumerate(u_steps):
        th = C.lerp(th0, th1, u)
        tip_h = math.exp(-((min(u, 1.0 - u) / 0.15) ** 2))
        cy, cz = R * math.cos(th), R * math.sin(th)
        ny, nz = math.cos(th), math.sin(th)
        is_end = (i == 0) or (i == n_maj)
        loop = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            jag = (0.00045 * math.sin(3.0 * ph + (0.0 if i == 0 else 1.7))) if is_end else 0.0
            rx = r * math.sin(ph) + jag * 0.40
            rr = r * (0.94 if is_end else 1.0) * math.cos(ph)
            ty = -math.sin(th) * jag
            tz = math.cos(th) * jag
            v = bm.verts.new(Vector((rx, cy + rr * ny + ty, cz + rr * nz + tz)))
            v[ly_heat] = tip_h
            loop.append(v)
        rings.append(loop)
    for i in range(n_maj):
        r0, r1 = rings[i], rings[i + 1]
        is_rim = (i == 0) or (i == n_maj - 1)
        for j in range(n_min):
            jn = (j + 1) % n_min
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = 1 if is_rim else 0
            f.smooth = not is_rim
    for cap in (list(reversed(rings[0])), rings[-1]):
        fc = bm.faces.new(cap)
        fc.material_index, fc.smooth = 1, False
    return _finish_mesh(name, bm, [mats[body_mat_key], mats["sheared_steel_hot"]], col, mail_root)


def _animate_flying_c_half(
    obj: Any, p0: Vector, r0_euler: Euler, fling_disp: tuple[float, float, float],
    spin_rad: tuple[float, float, float],
) -> None:
    """Strictly hide C-half until f=740, then fling radially outward from bullet flanks (ZERO X-chopsticks!)."""
    SA.keyframe_visibility(obj, windows=[(740, 852)], total_frames=C.TOTAL_FRAMES)
    disp = Vector(fling_disp)
    for f in sorted(set(list(range(738, 853, 3)) + [740, 752, 762, 772, 792, 820, 852])):
        u = C.smoothstep(740.0, 804.0, float(f))
        t_post = max(0.0, (f - 804.0) / float(C.FPS))
        obj.location = p0 + disp * (u ** 0.82) + disp * (0.35 * t_post)
        obj.rotation_euler = Euler((
            r0_euler.x + spin_rad[0] * u,
            r0_euler.y + spin_rad[1] * u,
            r0_euler.z + spin_rad[2] * u,
        ), "XYZ")
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))


def build_splitting_hero_rings(col: Any, mats: dict[str, Any], mail_root: Any) -> tuple[tuple[Any, Any], tuple[Any, ...]]:
    """Build 2 intact strained tori (1..739), 4 cooling-ember C-halves + 4 rivets (740..852), & 4 breach-lip C-remnants (853..1080)."""
    ring_a, xf_a = _build_intact_strained_ring("Hero_Ring_A", 0, 0, col, mats, mail_root)
    ring_b, xf_b = _build_intact_strained_ring("Hero_Ring_B", 1, 0, col, mats, mail_root)

    # 4 genuine curved 175-190 deg C-shaped ring halves with cooling volcanic-ember glow flinging radially outward at 0772!
    c_specs = (
        ("Hero_Ring_Snap_0", xf_a, 182.0, 20.0, (-0.004, -0.0155, -0.0135), (-0.55, 0.38, -0.70)),
        ("Hero_Ring_Snap_1", xf_a, 176.0, 202.0, (-0.003, +0.0145, -0.0140), (0.48, -0.42, 0.65)),
        ("Hero_Ring_Snap_2", xf_b, 186.0, 12.0, (-0.004, -0.0145, +0.0155), (-0.42, -0.35, 0.72)),
        ("Hero_Ring_Snap_3", xf_b, 178.0, 195.0, (-0.002, +0.0150, +0.0140), (0.52, 0.44, -0.62)),
    )
    for nm, xf, arc_d, st_d, disp, spin in c_specs:
        c_obj = _build_curved_c_half(nm, arc_d, st_d, col, mats, mail_root, body_mat_key="hero_snap_body")
        _animate_flying_c_half(c_obj, xf.to_translation(), xf.to_euler("XYZ"), disp, spin)

    # 4 torn curved dark-steel C-ring remnants flared outward along -X around entry breach crater at f=853..1080 (0995!)
    for idx, (loc, rot_d, arc_d) in enumerate((
        ((-0.011, -0.021, +0.019), (26.0, -58.0, -38.0), 192.0),
        ((-0.008, +0.020, -0.019), (-30.0, 64.0, 44.0), 184.0),
        ((-0.012, -0.019, -0.020), (-34.0, -54.0, 32.0), 178.0),
        ((-0.009, +0.019, +0.021), (32.0, 60.0, -42.0), 188.0),
    )):
        rem = _build_curved_c_half(f"Hero_Breach_Rim_Torn_{idx}", arc_d, 15.0 + idx * 95.0, col, mats, mail_root, body_mat_key="mail_shirt")
        rem.location = loc
        rem.rotation_euler = Euler(tuple(math.radians(a) for a in rot_d), "XYZ")
        SA.keyframe_visibility(rem, windows=[(853, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 4 dark forged steel popped rivets — strictly hidden via CONSTANT keyframes until f=740!
    rivet_objs: list[Any] = []
    rivet_specs = (
        ("Hero_Ring_A_Rivet_Front", xf_a, -1.0, (-0.013, -0.016, -0.011)),
        ("Hero_Ring_A_Rivet_Rear", xf_a, 1.0, (-0.009, +0.013, -0.015)),
        ("Hero_Ring_B_Rivet_Front", xf_b, -1.0, (-0.014, +0.014, +0.014)),
        ("Hero_Ring_B_Rivet_Rear", xf_b, 1.0, (-0.008, -0.014, +0.013)),
    )
    for idx_r, (nm, xf, sign_x, target_disp) in enumerate(rivet_specs):
        r_obj = _build_rivet_pin_mesh(nm, mats["rivet_steel"], col, mail_root)
        SA.keyframe_visibility(r_obj, windows=[(740, 852)], total_frames=C.TOTAL_FRAMES)
        p0 = (xf @ Vector((0.0, C.RING_MAJ_R, 0.0))) + Vector((sign_x * C.RING_WIRE_R * 0.5, 0.0, 0.0))
        disp = Vector(target_disp)
        for f in sorted(set(list(range(738, 853, 3)) + [740, 750, 760, 772, 788, 815, 852])):
            u = C.rivet_snap_progress(f)
            t_post = max(0.0, (f - 788.0) / float(C.FPS))
            r_obj.location = p0 + disp * u + disp * (0.45 * t_post) + Vector((0.0, 0.0, -0.05 * t_post * t_post))
            r_obj.rotation_euler = Euler((u * 8.5 * sign_x, u * 11.0 + 0.6 * idx_r, u * 7.0), "XYZ")
            r_obj.keyframe_insert("location", frame=f)
            r_obj.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(r_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
        rivet_objs.append(r_obj)

    return (ring_a, ring_b), tuple(rivet_objs)
