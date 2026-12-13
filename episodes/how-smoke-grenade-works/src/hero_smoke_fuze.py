"""hero_smoke_fuze.py — M201A1 GLB Fuze/Spoon/Pin, Internal Spring Striker & Beat 1A Tactical Glove (<= 350 lines)."""
from __future__ import annotations

import math
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import smoke_contract as C
import smoke_env
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GLOVE_ZIP = cc0.DEFAULT_CACHE_DIR / "mpfb_packs" / "gloves01_cc0.zip"
VEC3 = tuple[float, float, float]


def _set_mat(obj: Any, mat: Any) -> None:
    if obj is None or obj.type != "MESH" or mat is None:
        return
    if obj.data.materials:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)


def _force_xyz(obj: Any) -> None:
    """Convert glTF QUATERNION rotation into clean XYZ Euler so keyframed `rotation_euler` always evaluates."""
    if obj.rotation_mode != "XYZ":
        q = obj.rotation_quaternion.copy() if obj.rotation_mode == "QUATERNION" else obj.rotation_euler.to_quaternion()
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = q.to_euler("XYZ")


def _mesh_from_bm(col: Any, name: str, bm: Any, mats_l: list[Any], smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats_l:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_pivot(col: Any, name: str, loc: VEC3, parent: Any) -> Any:
    pv = bpy.data.objects.new(name, None)
    pv.empty_display_type, pv.empty_display_size = "PLAIN_AXES", 0.015
    pv.rotation_mode = "XYZ"
    pv.location = Vector(loc)
    pv.parent = parent
    col.objects.link(pv)
    return pv


def _bake_glb_mesh_world(src: Any, shift: Vector, new_name: str, mat: Any, col: Any, parent: Any, pivot_loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    """Copy a glTF mesh with its world transform baked into local space relative to `pivot_loc` (`rotation_mode='XYZ'`)."""
    me = src.data.copy()
    me.name = f"{new_name}_Mesh"
    mw = Matrix.Translation(shift - Vector(pivot_loc)) @ src.matrix_world
    me.transform(mw)
    me.update()
    obj = bpy.data.objects.new(new_name, me)
    obj.rotation_mode = "XYZ"
    obj.location = Vector(pivot_loc)
    obj.parent = parent
    col.objects.link(obj)
    _set_mat(obj, mat)
    return obj


def _build_glb_fuze_hardware(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Import real sculpted `tactical_grenade_fuze_alt.glb` Fuze, Safety Spoon, Pull Ring & Cotter Pin."""
    glb_path = ASSETS_DIR / "tactical_grenade_fuze_alt.glb"
    tmp_root = cc0.import_3d_asset(glb_path, root_name="_Tmp_Fuze_Import", collection=col, ground_z0=True)
    bpy.context.view_layer.update()
    parts = {ch.name: ch for ch in tmp_root.children if ch.type == "MESH"}
    for ch in tmp_root.children:
        _force_xyz(ch)

    # Shift GLB cylinder axis (-0.0087, +0.0113, 0.1074) -> cleanly 0.6mm above M18 neck collar (Z=0.1162 -> 0.1168)
    base_shift = Vector((0.0087, -0.0113, 0.0094))
    fuze_head = _bake_glb_mesh_world(parts["Fuze_Head"], base_shift, "Hero_Smoke_Fuze_Head", mats.get("fuze_gunmetal"), col, root)

    # Safety Spoon: keep top hinge seated over fuze head, flare lower arm outward to hug 64mm OD AN-M18 wall cleanly!
    spoon_pv = _make_pivot(col, "Hero_Smoke_Spoon_Pivot", C.SPOON_PIVOT, root)
    spoon = _bake_glb_mesh_world(
        parts["Safety_Spoon"], base_shift + Vector((0.0020, 0.0, 0.0010)),
        "Hero_Smoke_Safety_Spoon", mats.get("safety_spoon_olive"), col, spoon_pv, pivot_loc=C.SPOON_PIVOT,
    )
    spoon.location = Vector((0.0, 0.0, 0.0))
    px0, py0, pz0 = C.SPOON_PIVOT
    for v in spoon.data.vertices:
        wz = pz0 + v.co.z
        if wz < 0.122:
            flare = C.smoothstep(0.122, 0.105, wz) * 0.0125
            v.co.x += flare
            wx = px0 + v.co.x
            wy = py0 + v.co.y
            r_xy = math.hypot(wx, wy)
            if r_xy < 0.0342:
                v.co.x += (0.0342 - r_xy)
    spoon.data.update()

    # Pull Ring & Cotter Pin rigidly locked together (rotated -90 deg Z so split steel shaft runs along X through M201A1 bore!)
    pin_pv = _make_pivot(col, "Hero_Smoke_Pin_Pivot", (0.0, 0.0, 0.0), root)
    pin_ctr = Vector((0.0, 0.0, 0.1352))
    pin_rot = Matrix.Translation(pin_ctr + Vector((-0.0038, 0.0, -0.0020))) @ Matrix.Rotation(math.radians(-90.0), 4, "Z") @ Matrix.Translation(-pin_ctr)
    pull_ring = _bake_glb_mesh_world(parts["Pull_Ring_A"], base_shift, "Hero_Smoke_Pull_Ring", mats.get("pull_pin_steel"), col, pin_pv)
    cotter_pin = _bake_glb_mesh_world(parts["Cotter_Pin_B"], base_shift, "Hero_Smoke_Cotter_Pin", mats.get("pull_pin_steel"), col, pin_pv)
    for obj_p in (pull_ring, cotter_pin):
        obj_p.data.transform(pin_rot)
        obj_p.data.update()
    # Extend split cotter-pin legs slightly along +X so shaft visibly emerges cleanly from the M201A1 bore during f=42 extraction
    eye_x = min(v.co.x for v in cotter_pin.data.vertices)
    for v in cotter_pin.data.vertices:
        if v.co.x > eye_x + 0.004:
            v.co.x = eye_x + (v.co.x - eye_x) * 1.24
    cotter_pin.data.update()

    # Remove unused temporary GLB container & Body/Inner/Alt parts
    for ch in list(tmp_root.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(tmp_root, do_unlink=True)

    # Animate Pin extraction: seated f=1..4, mid-slide cleanly out of bore at f=42, clears bore by f=58, exits -X by f=90
    for f in sorted(set(list(range(1, 96, 3)) + [1, C.EV["pin_pull"], 24, 42, 48, C.EV["spoon_ping"], 64, 92])):
        u_mid = C.smoothstep(float(C.EV["pin_pull"]), 46.0, float(f))
        u_out = C.smoothstep(46.0, 74.0, float(f))
        extra = C.smoothstep(70.0, 92.0, float(f))
        pin_pv.location = Vector((-0.021 * u_mid - 0.068 * u_out - 0.085 * extra, -0.004 * u_out, 0.002 * u_mid + 0.012 * u_out))
        pin_pv.rotation_euler = Euler((0.0, math.radians(-12.0 * extra), math.radians(8.0 * extra)), "XYZ")
        pin_pv.keyframe_insert("location", frame=f)
        pin_pv.keyframe_insert("rotation_euler", frame=f)
    SA.keyframe_visibility(pull_ring, [(1, 90)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(cotter_pin, [(1, 90)], C.TOTAL_FRAMES)

    # Animate Safety Spoon flinging +X at EV["spoon_ping"]=58 and resting FLAT on its curved flank at Z=0.0006m in Beat 1B frame!
    sx0, sy0, sz0 = C.SPOON_PIVOT
    land_x, land_y, _ = smoke_env.PROVING_YARD_ANCHORS["spoon_landing_zone"]
    rest_euler = Euler((math.radians(90.0), math.radians(180.0), math.radians(-22.0)), "XYZ")
    r_mat = rest_euler.to_matrix()
    r_pts = [r_mat @ v.co for v in spoon.data.vertices]
    ctr_x = 0.5 * (min(p.x for p in r_pts) + max(p.x for p in r_pts))
    ctr_y = 0.5 * (min(p.y for p in r_pts) + max(p.y for p in r_pts))
    rest_px, rest_py, rest_pz = (land_x - 0.008) - ctr_x, land_y - ctr_y, 0.0006 - min(p.z for p in r_pts)
    for f in sorted(set(list(range(54, 150, 2)) + [1, 57, 58, 72, 78, 96, 104, 138, 200, 1314, C.TOTAL_FRAMES])):
        if f <= C.EV["spoon_ping"]:
            spoon_pv.location, spoon_pv.rotation_euler = Vector((sx0, sy0, sz0)), Euler((0.0, 0.0, 0.0), "XYZ")
        elif f <= 78:
            u = C.clamp((f - C.EV["spoon_ping"]) / 20.0, 0.0, 1.0)
            wx = C.lerp(sx0, C.lerp(sx0, rest_px, 0.82), u)
            wy = C.lerp(sy0, rest_py, u)
            wz = max(rest_pz + 0.002, C.lerp(sz0, rest_pz, u * u) + 0.044 * math.sin(math.pi * u))
            spoon_pv.location = Vector((wx, wy, wz))
            spoon_pv.rotation_euler = Euler((math.radians(90.0 * u), math.radians(180.0 * u), math.radians(-22.0 * u)), "XYZ")
        else:
            b = C.clamp((f - 78.0) / 24.0, 0.0, 1.0)
            sb = C.smoothstep(0.0, 1.0, b)
            wx = C.lerp(C.lerp(sx0, rest_px, 0.82), rest_px, sb)
            wz = rest_pz + 0.015 * math.sin(math.pi * b) * (1.0 - b)
            wob = 1.0 - sb
            spoon_pv.location = Vector((wx, rest_py, wz))
            spoon_pv.rotation_euler = Euler((math.radians(90.0 - 7.0 * wob), math.radians(180.0 - 9.0 * wob), math.radians(-22.0)), "XYZ")
        spoon_pv.keyframe_insert("location", frame=f)
        spoon_pv.keyframe_insert("rotation_euler", frame=f)
    return {"fuze_head": fuze_head, "spoon_pivot": spoon_pv, "spoon": spoon, "pin_pivot": pin_pv, "pull_ring": pull_ring, "cotter_pin": cotter_pin}


def _helix_ring_pts(u: float, turns: float, r_back: float, r_front: float, y0: float, y1: float, twist_rad: float, rw: float, n_sides: int) -> list[Vector]:
    """Compute circular wire cross-section vertices along a Y-axis helical torsion spring coil."""
    theta = u * turns * 2.0 * math.pi + twist_rad * u
    r_c = C.lerp(r_back, r_front, u)
    cy = C.lerp(y0, y1, u)
    ctr = Vector((r_c * math.cos(theta), cy, r_c * math.sin(theta)))
    rad_dir = Vector((math.cos(theta), 0.0, math.sin(theta)))
    ax_dir = Vector((0.0, 1.0, 0.0))
    return [ctr + (rad_dir * math.cos(2.0 * math.pi * s / n_sides) + ax_dir * math.sin(2.0 * math.pi * s / n_sides)) * rw for s in range(n_sides)]


def _build_torsion_spring_obj(col: Any, mats: dict[str, Any], root: Any, pivot_loc: VEC3) -> Any:
    """Build visible 5.5-coil steel torsion spring with shape-keyed uncoiling + damped spring ring at f=231."""
    n_steps, n_sides, rw = 104, 8, 0.00046
    bm = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        u = i / float(n_steps)
        pts = _helix_ring_pts(u, 5.5, 0.0034, 0.0026, 0.0044, -0.0046, 0.0, rw, n_sides)
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(n_steps):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_sides):
            s2 = (s + 1) % n_sides
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    spring = _mesh_from_bm(col, "Hero_Smoke_Torsion_Spring", bm, [mats.get("pull_pin_steel")], True, root, pivot_loc)

    # Shape key: tightly wound cocked coil -> expanded/unwound uncoiled coil as striker snaps 180 deg!
    spring.shape_key_add(name="Basis", from_mix=False)
    sk = spring.shape_key_add(name="Uncoiled", from_mix=False)
    idx = 0
    for i in range(n_steps + 1):
        u = i / float(n_steps)
        pts = _helix_ring_pts(u, 4.95, 0.0041, 0.0033, 0.0048, -0.0050, -0.45, rw, n_sides)
        for p in pts:
            sk.data[idx].co = p
            idx += 1

    SA.keyframe_visibility(spring, [(201, 1263)], C.TOTAL_FRAMES)
    for f in sorted(set(list(range(228, 256, 1)) + [201, 230, 231, 239, 395, 1263])):
        u = C.striker_angle_deg(float(f)) / 150.0
        dt = max(0.0, float(f - (C.EV["striker_snap"] + 8)))
        ring_osc = 0.08 * math.exp(-dt * 0.28) * math.sin(dt * 1.45) if f >= C.EV["striker_snap"] + 8 else 0.0
        sk.value = C.clamp(u + ring_osc, 0.0, 1.0)
        sk.keyframe_insert("value", frame=f)
        spring.rotation_euler = Euler((0.0, math.radians(-26.0 * u - 4.0 * ring_osc), 0.0), "XYZ")
        spring.keyframe_insert("rotation_euler", frame=f)
    return spring


def _build_m201a1_internal_striker(col: Any, mats: dict[str, Any], root: Any, fuze_head: Any) -> dict[str, Any]:
    """Machined M201A1 cutaway striker hammer (180 deg snap), 5.5-coil steel torsion spring, brass primer & delay housing."""
    SA.keyframe_visibility(fuze_head, [(1, 200), (1264, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)

    # Half-sectioned machined M201A1 fuze body cutaway (rear 210 deg open toward -Y)
    bm_f = bmesh.new()
    segs = 32
    r_o, r_i, z0, z1 = 0.0112, 0.0086, C.FUZE_BASE_Z + 0.0005, C.FUZE_TOP_Z - 0.002
    a_start, a_end = math.radians(-15.0), math.radians(195.0)
    rings = []
    for k in range(segs + 1):
        a = C.lerp(a_start, a_end, k / float(segs))
        ca, sa = math.cos(a), math.sin(a)
        rings.append([
            bm_f.verts.new((r_o * ca, r_o * sa, z0)), bm_f.verts.new((r_o * ca, r_o * sa, z1)),
            bm_f.verts.new((r_i * ca, r_i * sa, z1)), bm_f.verts.new((r_i * ca, r_i * sa, z0)),
        ])
    for k in range(segs):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(4):
            f = bm_f.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4]))
            f.material_index = 0 if j == 0 else (1 if j in (1, 3) else 0)
    for r_end, rev in ((rings[0], True), (rings[-1], False)):
        f = bm_f.faces.new(tuple(reversed(r_end)) if rev else tuple(r_end))
        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_f, faces=list(bm_f.faces))
    fuze_cut = _mesh_from_bm(col, "Hero_Smoke_Fuze_Cutaway", bm_f, [mats.get("fuze_gunmetal"), mats.get("cutaway_steel_bevel")], True, root)
    SA.keyframe_visibility(fuze_cut, [(201, 1263)], C.TOTAL_FRAMES)

    # Brass percussion primer cup at C.PRIMER_POS = (0, 0, 0.128)
    bm_pr = bmesh.new()
    bmesh.ops.create_cone(bm_pr, cap_ends=True, cap_tris=False, segments=32, radius1=0.0044, radius2=0.0044, depth=0.0042, matrix=Matrix.Translation(C.PRIMER_POS))
    bmesh.ops.bevel(bm_pr, geom=list(bm_pr.edges), offset=0.0005, segments=2, affect="EDGES", clamp_overlap=True)
    primer = _mesh_from_bm(col, "Hero_Smoke_Brass_Primer", bm_pr, [mats.get("brass_primer")], True, root)
    SA.keyframe_visibility(primer, [(201, 1263)], C.TOTAL_FRAMES)

    # Cutaway stainless delay-fuse housing tube (Z = 0.098..0.126m, rear 200 deg)
    bm_dt = bmesh.new()
    dt_rings = []
    for k in range(25):
        a = C.lerp(math.radians(-10.0), math.radians(190.0), k / 24.0)
        ca, sa = math.cos(a), math.sin(a)
        dt_rings.append([
            bm_dt.verts.new((0.0056 * ca, 0.0056 * sa, C.DELAY_FUSE_Z[0])),
            bm_dt.verts.new((0.0056 * ca, 0.0056 * sa, C.DELAY_FUSE_Z[1])),
            bm_dt.verts.new((0.0041 * ca, 0.0041 * sa, C.DELAY_FUSE_Z[1])),
            bm_dt.verts.new((0.0041 * ca, 0.0041 * sa, C.DELAY_FUSE_Z[0])),
        ])
    for k in range(24):
        r0, r1 = dt_rings[k], dt_rings[k + 1]
        for j in range(4):
            f = bm_dt.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4]))
            f.material_index = 0
    for r_end, rev in ((dt_rings[0], True), (dt_rings[-1], False)):
        f = bm_dt.faces.new(tuple(reversed(r_end)) if rev else tuple(r_end))
        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_dt, faces=list(bm_dt.faces))
    delay_tube = _mesh_from_bm(col, "Hero_Smoke_Delay_Tube", bm_dt, [mats.get("inner_steel_liner"), mats.get("cutaway_steel_bevel")], True, root)
    SA.keyframe_visibility(delay_tube, [(201, 1263)], C.TOTAL_FRAMES)

    # Spring-loaded M201A1 Striker Hammer pivoting at (+0.0056, 0.0, 0.1362), snapping full 180 deg onto primer!
    pivot_loc = (0.0056, 0.0, 0.1362)
    torsion_spring = _build_torsion_spring_obj(col, mats, root, pivot_loc)
    striker_pv = _make_pivot(col, "Hero_Smoke_Striker_Pivot", pivot_loc, root)
    bm_st = bmesh.new()
    # Central machined hinge axle pin through the 5.5-coil torsion spring
    bmesh.ops.create_cone(bm_st, cap_ends=True, cap_tris=False, segments=20, radius1=0.0017, radius2=0.0017, depth=0.0115, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    # Striker driving leg + hammer arm + precision conical firing pin (lands dead-center Z=0.1304 at -180 deg)
    bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((0.0036, 0.0, 0.0016)) @ Matrix.Diagonal((0.0084, 0.0044, 0.0028, 1.0)))
    bmesh.ops.create_cone(bm_st, cap_ends=True, cap_tris=False, segments=16, radius1=0.0017, radius2=0.00045, depth=0.0042, matrix=Matrix.Translation((0.0056, 0.0, 0.0037)))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.00035, segments=2, affect="EDGES", clamp_overlap=True)
    striker = _mesh_from_bm(col, "Hero_Smoke_Striker_Hammer", bm_st, [mats.get("striker_steel")], True, striker_pv)
    SA.keyframe_visibility(striker, [(201, 1263)], C.TOTAL_FRAMES)

    for f in sorted(set(list(range(228, 252, 1)) + [201, 230, 231, 239, 395, 1263])):
        ang = C.striker_angle_deg(float(f)) * (180.0 / 150.0)
        # Subtle 4-deg elastic primer rebound right after impact (f=239..246)
        if 239 <= f <= 246:
            dt = float(f - 239)
            ang = 180.0 - 4.5 * math.exp(-dt * 0.45) * abs(math.sin(dt * 1.15))
        striker_pv.rotation_euler = Euler((0.0, math.radians(-ang), 0.0), "XYZ")
        striker_pv.keyframe_insert("rotation_euler", frame=f)

    return {
        "fuze_cut": fuze_cut, "primer": primer, "delay_tube": delay_tube,
        "torsion_spring": torsion_spring, "striker_pivot": striker_pv, "striker": striker,
    }


def _build_tactical_glove(col: Any, mats: dict[str, Any], root: Any, pin_pv: Any) -> Any:
    """Beat 1A pin-pull showcase: omit hand/glove mesh so zero low-poly fingers distract from M18 pin & lever."""
    return None


def build_fuze_and_glove(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Assemble real GLB M201A1 fuze hardware, cutaway 180-deg striker/torsion-spring/primer & delay-tube."""
    hw = _build_glb_fuze_hardware(col, mats, root)
    internal = _build_m201a1_internal_striker(col, mats, root, hw["fuze_head"])
    glove = _build_tactical_glove(col, mats, root, hw["pin_pivot"])
    return {**hw, **internal, "glove": glove}
