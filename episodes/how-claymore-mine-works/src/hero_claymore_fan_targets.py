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

    import hero_claymore_mine as HM
    b_co, c_co, g_co, f_co = sk_basis.data, sk_cut.data, sk_glint.data, sk_fan.data
    for v0, v1, org, d, jitter in ball_ranges:
        dist = _MAX_TRAVEL_M * jitter
        dv = Vector(d).normalized()
        shift = Vector((d[0] * dist, d[1] * dist, max(0.025 - org[2], d[2] * dist)))
        hide_cut = (org[2] > HM.epoxy_cut_z(org[1]) - 0.0022)
        ov_hide, ov_base = Vector((org[0] - 0.008, org[1], org[2])), Vector(org)
        for vi in range(v0, v1):
            c_co[vi].co = ov_hide if hide_cut else b_co[vi].co
            lp = (b_co[vi].co - ov_base) * 2.75
            # Distinct staggered supersonic metallic steel pellets catching blast gleam
            g_co[vi].co = ov_base + lp + dv * (lp.dot(dv) * 1.25)
            f_co[vi].co = b_co[vi].co + shift

    for f, cv in ((1, 1.0), (475, 1.0), (779, 1.0), (780, 0.0), (985, 0.0), (C.TOTAL_FRAMES, 0.0)):
        sk_cut.value = cv; sk_cut.keyframe_insert("value", frame=f)
    for f, gv in ((1, 0.0), (985, 0.0), (996, 1.0), (1244, 1.0)):
        sk_glint.value = gv; sk_glint.keyframe_insert("value", frame=f)
    for f in sorted(set(range(985, 1246, 3)) | {1, 474, 780, 985, 986, 995, 1005, 1025, 1098, 1135, 1158, 1244}):
        sk_fan.value = C.clamp(C.ball_flight_dist_m(float(f)) / _MAX_TRAVEL_M, 0.0, 1.60)
        sk_fan.keyframe_insert("value", frame=f)

    SA.set_fcurve_interp(balls_obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(balls_obj, [(475, 779), (986, 1244)], total_frames=C.TOTAL_FRAMES)
    return {"obj": balls_obj, "count": C.NUM_STEEL_BALLS, "neg_x_count": neg_x_count}


def _build_supersonic_ball_streaks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """260 vivid supersonic steel-bearing tracer streaks dominating 1005 60-deg fan + piercing targets in 1135."""
    bm, rng = bmesh.new(), random.Random(2026)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    ranges: list[tuple[int, int, tuple[float, float, float], tuple[float, float, float], float]] = []
    for b_idx in rng.sample(range(C.NUM_STEEL_BALLS), 260):
        org, d = C.steel_ball_origin_and_dir(b_idx)
        az = math.atan2(d[1], max(1e-4, d[0]))
        jitter = rng.uniform(0.56, 1.24) * (0.94 + 0.06 * math.cos(az * 2.0))
        dv = Vector(d).normalized()
        s_len, s_rad = rng.uniform(0.18, 0.42), rng.uniform(0.00048, 0.00105)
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
        for vi in range(v0, v1): sk1.data[vi].co = sk0.data[vi].co + shift
    for f in sorted(set(range(986, 1212, 3)) | {986, 995, 1005, 1025, 1098, 1135, 1158, 1210}):
        sk1.value = C.clamp(C.ball_flight_dist_m(float(f)) / _MAX_TRAVEL_M, 0.0, 1.60); sk1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(obj, [(986, 1210)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_preview_blast_eruption(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Unmistakable molten amber-gold directional blast eruption bursting off Claymore face at f=786..918 (`0820`)."""
    m_fire = mats.get("c4_detonation", mats.get("cap_flash"))
    out: list[Any] = []
    for i, (loc, rad, sd) in enumerate((
        ((0.12,  0.00, 0.145), (0.28, 0.19, 0.14), 3.1),
        ((0.24, -0.09, 0.155), (0.26, 0.14, 0.11), 7.4),
        ((0.24,  0.09, 0.155), (0.26, 0.14, 0.11), 11.8),
    )):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        rx, ry, rz = rad
        for v in bm.verts:
            p = v.co
            fwd = 1.0 + 0.65 * max(0.0, p.x) - 0.45 * max(0.0, -p.x)
            sp = 1.0 + 0.30 * math.sin(p.y * 7.5 + p.z * 6.8 + sd) * math.cos(p.x * 6.2 - sd)
            v.co = Vector((p.x * rx * fwd * sp, p.y * ry * sp, max(-loc[2] + 0.01, p.z * rz * sp)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = _mesh_obj(f"Claymore_PreviewBlast_{i}", bm, col, [m_fire], parent=parent, loc=loc)
        obj.visible_shadow = False
        for f in sorted(set(range(784, 922, 4)) | {786, 820, 882, 918}):
            g = C.normal_vector_glow(float(f)); sc = max(0.01, 0.20 + 0.95 * g)
            obj.scale = (sc * 1.15, sc, sc * 0.92); obj.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(obj, [(786, 918)], total_frames=C.TOTAL_FRAMES)
        out.append(obj)
    ld = bpy.data.lights.new("VFX_PreviewBlast_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.42, 0.04), 0.18, 0.0
    lo = bpy.data.objects.new("VFX_PreviewBlast_Light", ld); lo.location, lo.parent = (0.28, 0.0, 0.28), parent; col.objects.link(lo)
    for f in sorted(set(range(784, 922, 4)) | {786, 820, 882, 918}):
        ld.energy = 210.0 * C.normal_vector_glow(float(f)); ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return out


def _build_preview_fan_balls(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """235 gleaming steel pellets + 235 luminous warm-gold tracer streaks across 60-deg kill-zone (`0820`)."""
    tpl = bmesh.new()
    bmesh.ops.create_icosphere(tpl, subdivisions=2, radius=0.0092)
    tpl_v, tpl_f = [v.co.copy() for v in tpl.verts], [tuple(v.index for v in f.verts) for f in tpl.faces]
    tpl.free()
    bm, bm_s, ranges, s_ranges, rng = bmesh.new(), bmesh.new(), [], [], random.Random(8201)
    uv_s = bm_s.loops.layers.uv.new("UVMap")
    for idx in range(0, C.NUM_STEEL_BALLS, 3):
        org, d = C.steel_ball_origin_and_dir(idx)
        ov, dv = Vector(org), Vector(d).normalized()
        dist_max = rng.uniform(0.36, 4.18)
        v0 = len(bm.verts)
        bv = [bm.verts.new(co + ov) for co in tpl_v]
        for tri in tpl_f: bm.faces.new((bv[tri[0]], bv[tri[1]], bv[tri[2]]))
        ranges.append((v0, v0 + len(bv), dv * dist_max))
        s_len = rng.uniform(0.32, 0.72)
        h_pt, t_pt = ov, ov - dv * s_len
        sv0 = len(bm_s.verts)
        ret = bmesh.ops.create_cone(
            bm_s, cap_ends=True, cap_tris=False, segments=6, radius1=0.00025, radius2=rng.uniform(0.0028, 0.0046),
            depth=s_len, matrix=Matrix.Translation((h_pt + t_pt) * 0.5) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )
        v_set = set(ret["verts"])
        for v in ret["verts"]:
            for fc in v.link_faces:
                if all(fv in v_set for fv in fc.verts):
                    for lp in fc.loops:
                        lp[uv_s].uv = (0.5, C.clamp((lp.vert.co - t_pt).dot(dv) / max(1e-5, s_len), 0.0, 1.0))
        bm_s.verts.ensure_lookup_table()
        s_ranges.append((sv0, len(bm_s.verts), dv * dist_max))

    obj = _mesh_obj("Claymore_PreviewFan_Balls", bm, col, [mats.get("steel_ball")], parent=parent)
    sk0, sk1 = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Preview_Fan", from_mix=False)
    for v0, v1, shift in ranges:
        for vi in range(v0, v1): sk1.data[vi].co = sk0.data[vi].co + shift
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    sobj = _mesh_obj("Claymore_PreviewFan_Streaks", bm_s, col, [mats.get("preview_gold_tracer", mats.get("ball_streak"))], parent=parent)
    sobj.visible_shadow = False
    ss0, ss1 = sobj.shape_key_add(name="Basis", from_mix=False), sobj.shape_key_add(name="Preview_Streaks", from_mix=False)
    for v0, v1, shift in s_ranges:
        for vi in range(v0, v1): ss1.data[vi].co = ss0.data[vi].co + shift
    for f in sorted(set(range(784, 922, 3)) | {786, 820, 882, 918}):
        g = C.normal_vector_glow(float(f))
        sk1.value = g; sk1.keyframe_insert("value", frame=f)
        ss1.value = g; ss1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp((obj.data.shape_keys, sobj.data.shape_keys), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(786, 918)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sobj, [(786, 918)], total_frames=C.TOTAL_FRAMES)
    return [obj, sobj, *_build_preview_blast_eruption(col, mats, parent)]


def _build_normal_vector_rays(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Vivid diegetic glowing amber-gold/crimson 60-deg lethal fan projection + molten mine eruption + gold tracers."""
    mat_arc = mats.get("fan_arc", mats.get("normal_vector_ray"))
    bm_f, n_az, n_rad = bmesh.new(), 44, 20
    uv_f = bm_f.loops.layers.uv.new("UVMap")
    grid = []
    for ir in range(n_rad + 1):
        u_r = ir / float(n_rad); dist = 0.06 + 4.42 * u_r; row_v = []
        for ia in range(n_az + 1):
            v_a = ia / float(n_az); az = math.radians(-30.0 + 60.0 * v_a)
            y0 = (v_a - 0.5) * (C.MINE_W_M * 0.88)
            x0 = C.MINE_POS[0] + 0.016 - (y0 * y0) / (2.0 * C.MINE_CURVE_R_M)
            z_g = 0.14 * (1.0 - C.smoothstep(0.0, 0.25, u_r)) + 0.055 + 0.12 * u_r
            row_v.append(bm_f.verts.new((x0 + math.cos(az) * dist, y0 + math.sin(az) * dist, z_g)))
        grid.append(row_v)
    for ir in range(n_rad):
        for ia in range(n_az):
            fc = bm_f.faces.new((grid[ir][ia], grid[ir + 1][ia], grid[ir + 1][ia + 1], grid[ir][ia + 1]))
            u0, u1, v0, v1 = ir / float(n_rad), (ir + 1) / float(n_rad), ia / float(n_az), (ia + 1) / float(n_az)
            for lp, uv in zip(fc.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_f].uv = uv
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    fan_arc = _mesh_obj("Claymore_DirectionalFan_Arc", bm_f, col, [mat_arc], parent=parent)
    fan_arc.visible_shadow = False
    for f in sorted(set(range(784, 922, 3)) | {786, 820, 882, 918}):
        g = C.normal_vector_glow(float(f))
        fan_arc.scale = (max(0.001, g), max(0.001, 0.25 + 0.75 * g), 1.0); fan_arc.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(fan_arc, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(fan_arc, [(786, 918)], total_frames=C.TOTAL_FRAMES)
    return [fan_arc, *_build_preview_fan_balls(col, mats, parent)]


def build_hero_fan_and_targets(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 700 steel balls, 260 metallic streaks, 60-deg fan arc + preview balls + rays & 5 birch targets."""
    import hero_claymore_targets as HT
    stage_root, mine_root = local_roots.get("stage"), local_roots.get("mine") or local_roots.get("stage")
    return {
        "balls": _build_700_steel_balls(col, mats, stage_root),
        "streaks": _build_supersonic_ball_streaks(col, mats, stage_root),
        "normal_rays": _build_normal_vector_rays(col, mats, mine_root),
        "targets": HT.build_plywood_targets(col, mats, stage_root),
        "splinters": HT.build_plywood_splinter_burst(col, mats, stage_root),
    }
