"""hero_claymore_fan_targets.py — 700 Steel Balls 60° Fan, Sleek Normal Rays & Birch Targets (<= 340 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_MAX_TRAVEL_M = 6.20


def _import_glb(col: Any, filename: str) -> list[Any]:
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    out: list[Any] = []
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        out.append(obj)
    return out


def _set_smooth(obj: Any) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def _assign_mat(obj: Any, mat: Any) -> None:
    if obj is None or obj.type != "MESH" or mat is None:
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth:
        _set_smooth(obj)
    return obj


def _build_700_steel_balls(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """700 gleaming 3.2mm steel balls bursting forward out front of blast at f=1005 in a full 60-deg wedge."""
    tpl = bmesh.new()
    bmesh.ops.create_icosphere(tpl, subdivisions=2, radius=C.BALL_DIAM_M * 0.5)
    tpl_verts = [v.co.copy() for v in tpl.verts]
    tpl_faces = [tuple(v.index for v in f.verts) for f in tpl.faces]
    tpl.free()

    bm = bmesh.new()
    ball_ranges: list[tuple[int, int, tuple[float, float, float], tuple[float, float, float], float]] = []
    neg_x_count = 0
    rng = random.Random(4099)

    for idx in range(C.NUM_STEEL_BALLS):
        org, d = C.steel_ball_origin_and_dir(idx)
        if d[0] <= 0.0:
            neg_x_count += 1
        jitter = rng.uniform(0.76, 1.24)
        ov = Vector(org)
        v0 = len(bm.verts)
        b_verts = [bm.verts.new(co + ov) for co in tpl_verts]
        for tri in tpl_faces:
            bm.faces.new((b_verts[tri[0]], b_verts[tri[1]], b_verts[tri[2]]))
        ball_ranges.append((v0, v0 + len(b_verts), org, d, jitter))

    balls_obj = _mesh_obj("Claymore_SteelBalls_700", bm, col, [mats.get("steel_ball")], parent=parent)

    sk_basis = balls_obj.shape_key_add(name="Basis", from_mix=False)
    sk_basis.interpolation = "KEY_LINEAR"
    sk_cut = balls_obj.shape_key_add(name="Cutaway_StepBack", from_mix=False)
    sk_glint = balls_obj.shape_key_add(name="Flight_Glint_Scale", from_mix=False)
    sk_fan = balls_obj.shape_key_add(name="Fan_Launch_60deg", from_mix=False)
    sk_fan.slider_min, sk_fan.slider_max = 0.0, 1.65

    b_co, c_co, g_co, f_co = sk_basis.data, sk_cut.data, sk_glint.data, sk_fan.data
    for v0, v1, org, d, jitter in ball_ranges:
        dist = _MAX_TRAVEL_M * jitter
        dv = Vector(d).normalized()
        shift = Vector((d[0] * dist, d[1] * dist, max(0.025 - org[2], d[2] * dist)))
        hide_cut = (org[1] < 0.0 and org[2] > 0.1375)
        ov_hide, ov_base = Vector((org[0] - 0.008, org[1], org[2])), Vector(org)
        for vi in range(v0, v1):
            c_co[vi].co = ov_hide if hide_cut else b_co[vi].co
            lp = (b_co[vi].co - ov_base) * 2.25
            # Distinct staggered supersonic metallic steel pellets (no fused white broom-bristle rods)
            g_co[vi].co = ov_base + lp + dv * (lp.dot(dv) * 1.15)
            f_co[vi].co = b_co[vi].co + shift

    for f, cv in ((1, 1.0), (475, 1.0), (929, 1.0), (930, 0.0), (985, 0.0), (C.TOTAL_FRAMES, 0.0)):
        sk_cut.value = cv; sk_cut.keyframe_insert("value", frame=f)
    for f, gv in ((1, 0.0), (985, 0.0), (996, 1.0), (1244, 1.0)):
        sk_glint.value = gv; sk_glint.keyframe_insert("value", frame=f)
    for f in sorted(set(range(985, 1246, 3)) | {1, 474, 930, 985, 986, 995, 1005, 1025, 1098, 1135, 1158, 1244}):
        sk_fan.value = C.clamp(C.ball_flight_dist_m(float(f)) / _MAX_TRAVEL_M, 0.0, 1.60)
        sk_fan.keyframe_insert("value", frame=f)

    SA.set_fcurve_interp(balls_obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(balls_obj, [(475, 929), (986, 1244)], total_frames=C.TOTAL_FRAMES)
    return {"obj": balls_obj, "count": C.NUM_STEEL_BALLS, "neg_x_count": neg_x_count}


def _build_supersonic_ball_streaks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """150 deeply staggered wispy Mach vapor trails + metallic leading tip glints (breaks up white bristle wall)."""
    bm, rng = bmesh.new(), random.Random(2026)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    ranges: list[tuple[int, int, tuple[float, float, float], tuple[float, float, float], float]] = []
    for b_idx in rng.sample(range(C.NUM_STEEL_BALLS), 150):
        org, d = C.steel_ball_origin_and_dir(b_idx)
        az = math.atan2(d[1], max(1e-4, d[0]))
        jitter = rng.uniform(0.58, 1.28) * (0.94 + 0.06 * math.cos(az * 2.0))
        dv = Vector(d).normalized()
        s_len, s_rad = rng.uniform(0.12, 0.42), rng.uniform(0.00030, 0.00080)
        head_pt, tail_pt = Vector(org), Vector(org) - dv * s_len
        v0 = len(bm.verts)
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.00008, radius2=s_rad, depth=s_len,
            matrix=Matrix.Translation((head_pt + tail_pt) * 0.5) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )
        v_set = set(ret["verts"])
        for v in ret["verts"]:
            for f in v.link_faces:
                if all(fv in v_set for fv in f.verts):
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.5, C.clamp((lp.vert.co - tail_pt).dot(dv) / max(1e-5, s_len), 0.0, 1.0))
        bm.verts.ensure_lookup_table()
        ranges.append((v0, len(bm.verts), org, d, jitter))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj("Claymore_BallStreaks_Fan", bm, col, [mats.get("ball_streak")], parent=parent)
    obj.visible_shadow = False
    sk0, sk1 = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Streak_Flight", from_mix=False)
    sk1.slider_min, sk1.slider_max = 0.0, 1.65
    for v0, v1, org, d, jitter in ranges:
        dist = _MAX_TRAVEL_M * jitter
        shift = Vector((d[0] * dist, d[1] * dist, max(0.03 - org[2], d[2] * dist)))
        for vi in range(v0, v1):
            sk1.data[vi].co = sk0.data[vi].co + shift
    for f in sorted(set(range(986, 1212, 3)) | {986, 995, 1005, 1025, 1098, 1135, 1158, 1210}):
        sk1.value = C.clamp(C.ball_flight_dist_m(float(f)) / _MAX_TRAVEL_M, 0.0, 1.60); sk1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(obj, [(986, 1210)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_normal_vector_rays(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """9 sleek translucent golden-amber/cyan Fresnel trajectory beams anchored DIRECTLY to visible steel balls (row 4)."""
    mat_ray, rays = mats.get("normal_vector_ray", mats.get("wire_pulse")), []
    # Row 4 (z0=0.1298m < 0.1375m) has 100% visible steel balls across ALL 35 columns (ZERO floating tails over C-4 cavity!)
    row_vis, cols = 4, (1, 5, 9, 13, 17, 21, 25, 29, 33)
    shaft_len, tip_len = 0.145, 0.020
    for idx, col_i in enumerate(cols):
        org, d = C.steel_ball_origin_and_dir(row_vis * C.BALL_COLS + col_i)
        dv = Vector(d).normalized()
        start_pt = Vector(org) + dv * (C.BALL_DIAM_M * 0.5)
        bm = bmesh.new()
        uv_l = bm.loops.layers.uv.new("UVMap")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.00095, radius2=0.00060, depth=shaft_len,
                              matrix=Matrix.Translation((shaft_len * 0.5, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0034, radius2=0.00014, depth=tip_len,
                              matrix=Matrix.Translation((shaft_len + tip_len * 0.5, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for fc in bm.faces:
            for lp in fc.loops:
                lp[uv_l].uv = (C.clamp(lp.vert.co.x / (shaft_len + tip_len), 0.0, 1.0), 0.5)
        ray = _mesh_obj(f"Claymore_NormalRay_{idx:02d}", bm, col, [mat_ray], parent=parent, loc=tuple(start_pt))
        ray.rotation_euler = dv.to_track_quat("X", "Z").to_euler("XYZ")
        ray.visible_shadow = False
        for f in sorted(set(range(784, 922, 3)) | {786, 820, 882, 918}):
            g = C.normal_vector_glow(float(f))
            ray.scale = (max(0.001, g), max(0.001, 0.5 + 0.5 * g), max(0.001, 0.5 + 0.5 * g)); ray.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(ray, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ray, [(786, 918)], total_frames=C.TOTAL_FRAMES)
        rays.append(ray)
    return rays


def _build_plywood_splinter_burst(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """760 bright sunlit birch & charred plywood splinters exploding out all 5 targets (f=1098..1244)."""
    bm, shards, rng = bmesh.new(), [], random.Random(9001)
    for _t_idx, (tx, ty, tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg)
        rad_dir, tan_dir = Vector((math.cos(az), math.sin(az), 0.0)), Vector((-math.sin(az), math.cos(az), 0.0))
        for s_i in range(152):
            start = Vector((tx, ty, tz)) + rad_dir * rng.uniform(-0.02, 0.08) + tan_dir * rng.uniform(-0.24, 0.24) + Vector((0.0, 0.0, rng.uniform(-0.46, 0.46)))
            sx, sy, sz = rng.uniform(0.004, 0.014), rng.uniform(0.010, 0.042), rng.uniform(0.055, 0.210)
            rot_m = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), az + rng.uniform(-1.5, 1.5)), "XYZ").to_matrix().to_4x4()
            v0 = len(bm.verts)
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(start) @ rot_m @ Matrix.Diagonal((sx, sy, sz, 1.0)))
            mat_i = 0 if (s_i % 4 != 0) else 1
            for v in ret["verts"]:
                if (v.co - start).z > 0.0: v.co = start + (v.co - start) * 0.38
            for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = mat_i
            bm.verts.ensure_lookup_table()
            vel = rad_dir * rng.uniform(1.6, 5.4) + tan_dir * rng.uniform(-1.30, 1.30) + Vector((0.0, 0.0, rng.uniform(0.45, 1.90)))
            shards.append((v0, len(bm.verts), start, vel))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj("Plywood_SplinterChunks", bm, col, [mats.get("plywood_target"), mats.get("charred_wood", mats.get("plywood_target"))], parent=parent, smooth=False)
    sk0, sk_mid, sk_end = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Splinter_Mid", from_mix=False), obj.shape_key_add(name="Splinter_End", from_mix=False)
    for v0, v1, start, vel in shards:
        d_mid, d_end = vel * 0.48 + Vector((0.0, 0.0, -0.32)), vel * 1.18 + Vector((0.0, 0.0, -2.25))
        if start.z + d_end.z < 0.02: d_end.z = 0.02 - start.z
        for vi in range(v0, v1):
            sk_mid.data[vi].co, sk_end.data[vi].co = sk0.data[vi].co + d_mid, sk0.data[vi].co + d_end
    for f in sorted(set(range(1096, 1245, 4)) | {1098, 1118, 1135, 1158, 1244}):
        u = C.smoothstep(1096.0, 1172.0, float(f))
        sk_mid.value, sk_end.value = C.clamp(4.0 * u * (1.0 - u), 0.0, 1.0), C.clamp(u * u, 0.0, 1.0)
        sk_mid.keyframe_insert("value", frame=f); sk_end.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(1098, 1244)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_plywood_targets(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """5 sunlit birch plywood silhouettes shredded by jagged charred blowouts, ragged torn edges & birch splinters."""
    m_ply, m_scar = mats.get("plywood_target"), mats.get("charred_wood", mats.get("plywood_target"))
    m_ink, targets = mats.get("target_ink", m_scar), []
    for idx, (tx, ty, _tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg)
        pivot = bpy.data.objects.new(f"PlywoodTarget_Pivot_{idx}", None)
        pivot.location, pivot.rotation_euler, pivot.parent = (tx, ty, C.GROUND_Z), Euler((0.0, 0.0, az), "XYZ"), parent
        col.objects.link(pivot)

        use_human = idx in (1, 2, 3)
        glb_name, z_lift = ("plywood_human_silhouette.glb", 0.08) if use_human else ("plywood_uspsa_target.glb", 0.50)
        for o in _import_glb(col, glb_name):
            o.parent, o.location = pivot, (0.0, 0.0, z_lift); _assign_mat(o, m_ply)

        bm = bmesh.new()
        for sy in (-0.11, 0.11):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.022, sy, 0.36)) @ Matrix.Diagonal((0.032, 0.032, 0.72, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.022)) @ Matrix.Diagonal((0.36, 0.42, 0.044, 1.0)))
        _mesh_obj(f"PlywoodTarget_Stand_{idx}", bm, col, [m_ply], parent=pivot, smooth=False)

        bm_r, zc_ring, x_face = bmesh.new(), (0.86 if use_human else 0.90), -0.0096
        for r_mid, hw in ((0.042, 0.0038), (0.092, 0.0040), (0.142, 0.0042)):
            segs = 28
            in_v = [bm_r.verts.new((x_face, (r_mid - hw) * math.cos(2.0 * math.pi * k / segs), zc_ring + (r_mid - hw) * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
            out_v = [bm_r.verts.new((x_face, (r_mid + hw) * math.cos(2.0 * math.pi * k / segs), zc_ring + (r_mid + hw) * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
            for k in range(segs): bm_r.faces.new((in_v[k], out_v[k], out_v[(k + 1) % segs], in_v[(k + 1) % segs]))
        for dy, dz, sy, sz in ((0.0, 0.0, 0.042, 0.0045), (0.0, 0.0, 0.0045, 0.042)):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((x_face - 0.0002, dy, zc_ring + dz)) @ Matrix.Diagonal((0.0008, sy, sz, 1.0)))
        bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
        rings_obj = _mesh_obj(f"PlywoodTarget_Rings_{idx}", bm_r, col, [m_ink], parent=pivot, smooth=False); rings_obj.visible_shadow = False

        # Jagged charred blast holes + ragged torn perimeter edge blowouts & peeled birch veneer exit splinters
        bm_h, rng_t = bmesh.new(), random.Random(1337 + idx * 7919)
        z_lo, z_hi = (0.34, 1.26) if use_human else (0.58, 1.16)
        for hi in range(62):
            is_edge, is_cluster = hi < 10, 10 <= hi < 26
            pz = rng_t.uniform(z_lo + (0.06 if is_cluster else 0.0), z_hi - (0.06 if is_cluster else 0.0))
            half_w = 0.068 if (use_human and pz > 1.08) else (0.160 if use_human else 0.178)
            py = rng_t.choice((-half_w, half_w)) * rng_t.uniform(0.90, 1.04) if is_edge else rng_t.uniform(-half_w * 0.92, half_w * 0.92)
            r = rng_t.uniform(0.018, 0.040) if (is_cluster or is_edge) else rng_t.uniform(0.008, 0.019)
            ret = bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=9, radius1=r, radius2=r * rng_t.uniform(1.40, 1.95), depth=0.036,
                                        matrix=Matrix.Translation((0.003, py, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
            ctr = Vector((0.003, py, pz))
            for v in ret["verts"]:
                dv = v.co - ctr
                if math.hypot(dv.y, dv.z) > 1e-4:
                    j = rng_t.uniform(0.50, 1.62)
                    v.co = Vector((v.co.x, ctr.y + dv.y * j, ctr.z + dv.z * j))
            for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = 0
            if is_cluster or is_edge:
                for sp_k in range(4):
                    a_sp = sp_k * 1.57 + rng_t.uniform(-0.35, 0.35)
                    sp_c = Vector((0.024, py + math.cos(a_sp) * r * 0.95, pz + math.sin(a_sp) * r * 0.95))
                    ret_e = bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation(sp_c) @ Euler((a_sp, rng_t.uniform(0.32, 0.92), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.048, 0.009, rng_t.uniform(0.042, 0.095), 1.0)))
                    for v in ret_e["verts"]:
                        if (v.co - sp_c).x > 0.01: v.co = sp_c + (v.co - sp_c) * Vector((1.0, 0.35, 0.35))
                    for fc in {fc for v in ret_e["verts"] for fc in v.link_faces}: fc.material_index = 1
        holes = _mesh_obj(f"PlywoodTarget_Holes_{idx}", bm_h, col, [m_scar, m_ply], parent=pivot, smooth=False)
        SA.keyframe_visibility(holes, [(1099 + idx * 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

        tilt_deg = 16.5 + (idx % 3) * 4.0 + (2.5 if idx == 2 else 0.0)
        for f in sorted(set(range(1096, 1210, 4)) | {1, 1098, 1120, 1135, 1158, 1205, C.TOTAL_FRAMES}):
            u = C.smoothstep(1096.0, 1148.0, float(f) - idx * 1.2) ** 0.78
            vib = math.sin(f * 1.1 + idx) * 2.6 * u * (1.0 - u)
            pivot.rotation_euler = Euler((0.0, math.radians(tilt_deg * u + vib), az), "XYZ"); pivot.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(pivot, interp="BEZIER", handle_type="AUTO_CLAMPED")
        targets.append(pivot)
    return targets


def build_hero_fan_and_targets(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 700 steel balls, 340 curved-wave Mach streaks, 9 bold cyan-gold normal rays & 5 shredded birch targets."""
    stage_root, mine_root = local_roots.get("stage"), local_roots.get("mine") or local_roots.get("stage")
    return {
        "balls": _build_700_steel_balls(col, mats, stage_root),
        "streaks": _build_supersonic_ball_streaks(col, mats, stage_root),
        "normal_rays": _build_normal_vector_rays(col, mats, mine_root),
        "targets": _build_plywood_targets(col, mats, stage_root),
        "splinters": _build_plywood_splinter_burst(col, mats, stage_root),
    }
