"""hero_claymore_vfx_detail.py — Multi-Layer Wire Plasma, Varied Cap Sparks + Smoke Wisp, Backblast & Wood Dust (<= 220 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA


def _set_smooth(obj: Any) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def _mesh_obj(
    name: str, bm: Any, col: Any, mat: Any, parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = False,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, shadow
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    _set_smooth(obj)
    return obj


def _organic_lobe(
    name: str, subdiv: int, radii: tuple[float, float, float], amp: float, seed: float,
    col: Any, mat: Any, parent: Any, loc: tuple[float, float, float],
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    for v in bm.verts:
        p = v.co
        d = 1.0 + amp * (
            math.sin(p.x * 4.3 + seed) * math.cos(p.y * 5.1 - seed * 0.7) * math.sin(p.z * 4.7 + seed * 1.3)
            + 0.45 * math.sin(p.x * 9.7 - p.y * 8.3 + p.z * 7.9 + seed * 2.1)
        )
        v.co = Vector((p.x * rx * d, p.y * ry * d, p.z * rz * d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, col, mat, parent=parent, loc=loc, shadow=False)


def _point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float], radius: float, col: Any, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, radius, 0.0
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.parent = loc, parent
    col.objects.link(lo)
    return lo


def _build_tapered_spindle(name: str, length_x: float, r_max: float, col: Any, mat: Any, parent: Any) -> Any:
    """Smooth high-res teardrop plasma envelope along X (`UV.x` in [0..1]) hugging twin firing wire."""
    bm, n_u, n_v = bmesh.new(), 24, 18
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        x = (u - 0.5) * length_x
        # Teardrop surge profile: thicker toward leading head (u ~ 0.65), tapering smoothly to 0 at both ends
        r = r_max * (max(0.0, math.sin(math.pi * u)) ** 0.78) * (0.72 + 0.36 * u)
        rings.append([bm.verts.new((x, r * 1.15 * math.cos(2.0 * math.pi * iv / n_v), r * math.sin(2.0 * math.pi * iv / n_v))) for iv in range(n_v)])
    for iu in range(n_u):
        u0, u1 = iu / float(n_u), (iu + 1) / float(n_u)
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            fc = bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][ivn], rings[iu][ivn]))
            for lp, u in zip(fc.loops, (u0, u1, u1, u0)):
                lp[uv_l].uv = (u, iv / float(n_v))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, col, mat, parent=parent, shadow=False)


def _add_fine_arc_tube(bm: Any, pts: list[Vector], r_start: float, r_end: float, segs: int = 6, mat_i: int = 0) -> None:
    """Smooth continuous tapered electric filament along `pts` with material slot `mat_i`."""
    n = len(pts)
    if n < 2:
        return
    rings = []
    for i, p in enumerate(pts):
        u = i / float(n - 1)
        r = (r_start * (1.0 - u) + r_end * u) * (0.38 + 0.62 * math.sin(math.pi * u))
        tan = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((0.0, 1.0, 0.0))
        bx = tan.cross(up).normalized()
        by = tan.cross(bx).normalized()
        rings.append([bm.verts.new(p + (bx * math.cos(2.0 * math.pi * k / segs) + by * math.sin(2.0 * math.pi * k / segs)) * max(1e-5, r)) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])).material_index = mat_i


def _add_bold_chevron(bm: Any, cx: float, sc: float, z_base: float, mat_i: int) -> None:
    """Build one crisp solid 3D beveled glowing directional chevron (`>`) pointing +X along firing wire."""
    hw, hl, bt, ht = 0.017 * sc, 0.015 * sc, 0.0028 * sc, 0.0032 * sc
    for sy in (-1.0, 1.0):
        p0, p1 = Vector((cx - hl, sy * hw, z_base)), Vector((cx + hl * 0.85, 0.0, z_base + 0.004 * sc))
        dv = p1 - p0
        if dv.length < 1e-5: continue
        ret = bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation((p0 + p1) * 0.5) @ dv.normalized().to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((dv.length + bt * 0.6, bt, ht, 1.0)),
        )
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = mat_i


def _add_current_ring(bm: Any, cx: float, rad: float, tube_r: float, segs: int = 24, t_segs: int = 8, mat_i: int = 0) -> None:
    """Build one crisp glowing concentric electric current ring encircling the twin firing cable along X."""
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        ctr = Vector((cx, rad * ca, rad * sa))
        n_rad = Vector((0.0, ca, sa))
        n_ax = Vector((1.0, 0.0, 0.0))
        rings.append([bm.verts.new(ctr + (n_rad * math.cos(2.0 * math.pi * j / t_segs) + n_ax * math.sin(2.0 * math.pi * j / t_segs)) * tube_r) for j in range(t_segs)])
    for i in range(segs):
        inext = (i + 1) % segs
        for j in range(t_segs):
            jnext = (j + 1) % t_segs
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext])).material_index = mat_i


def build_wire_pulse(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Brilliant crackling cyan-blue + white-gold lightning surge bolt + 5 glowing concentric current rings (`0155`, `0210`)."""
    pulse_root = bpy.data.objects.new("VFX_WirePulse_Root", None)
    pulse_root.parent = parent
    col.objects.link(pulse_root)
    m_core = mats.get("wire_plasma_core", mats.get("wire_pulse"))
    m_halo = mats.get("wire_plasma_halo", mats.get("wire_pulse"))
    m_gold = mats.get("wire_gold_arc", m_core)
    _build_tapered_spindle("VFX_WirePulse_Core", 0.22, 0.0042, col, m_core, pulse_root)
    _build_tapered_spindle("VFX_WirePulse_Halo", 0.26, 0.0115, col, m_halo, pulse_root)

    bm, rng = bmesh.new(), random.Random(309)
    # 20 vivid jagged cyan-blue & white-gold lightning surge arcs snapping radially around the raised twin cable
    for ai in range(20):
        mat_i = 1 if (ai % 3 == 0) else 0
        n_pts, ang0 = 14, ai * 0.42 + rng.uniform(-0.22, 0.22)
        len_a, x_off, pts = rng.uniform(0.070, 0.165), rng.uniform(-0.028, 0.028), []
        for k in range(n_pts):
            u = k / float(n_pts - 1); env = math.sin(math.pi * u)
            px = x_off + (u - 0.5) * len_a
            swirl = ang0 + u * rng.uniform(3.2, 6.4)
            rad = (0.0034 + 0.0165 * env) * (0.55 + 0.45 * abs(math.sin(u * 25.0 + ai)))
            zig = (1.0 if (k % 2 == 0) else -1.0) * 0.0046 * env
            pts.append(Vector((px, math.cos(swirl) * rad + zig, math.sin(swirl) * rad * 0.85 + 0.0045 * env + abs(zig) * 0.65)))
        _add_fine_arc_tube(bm, pts, 0.00105, 0.00022, segs=6, mat_i=mat_i)
        if ai % 2 == 0 and len(pts) >= 8:
            p_mid = pts[len(pts) // 2]
            b_dir = Vector((rng.uniform(-0.018, 0.026), rng.uniform(-0.022, 0.022), rng.uniform(0.008, 0.024)))
            b_pts = [p_mid + b_dir * (j / 4.0) + Vector((0.0, (0.0028 if j % 2 else -0.0028), rng.uniform(0.0, 0.003))) for j in range(5)]
            _add_fine_arc_tube(bm, b_pts, 0.00062, 0.00014, segs=5, mat_i=1 - mat_i)
    # 5 glowing concentric electric current rings pulsing cleanly around the twin firing cable
    for cx, rad, tr, mi in (
        (-0.115, 0.014, 0.0011, 0), (-0.058, 0.020, 0.0014, 1), (0.000, 0.025, 0.0017, 0),
        ( 0.056, 0.021, 0.0015, 1), ( 0.112, 0.015, 0.0012, 0),
    ):
        _add_current_ring(bm, cx, rad, tr, segs=24, t_segs=8, mat_i=mi)
    # 4 crisp leading/trailing electric directional chevrons (`>>`)
    for cx, sc, z_b, mi in ((-0.155, 0.85, 0.014, 0), (-0.095, 1.05, 0.017, 1), (0.095, 1.12, 0.018, 1), (0.155, 0.92, 0.015, 0)):
        _add_bold_chevron(bm, cx, sc, z_b, mi)
    for i in range(28):
        sx, sy, sz = rng.uniform(-0.11, 0.11), rng.uniform(-0.026, 0.026), rng.uniform(-0.004, 0.026)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0009, 0.0017), matrix=Matrix.Translation((sx, sy, sz)))
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = 1 if (i % 2 == 0) else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    arcs = _mesh_obj("VFX_WirePulse_MicroArcs", bm, col, [m_core, m_gold], parent=pulse_root)

    plight = _point_light("VFX_WirePulse_Light", C.CLACKER_POS, (0.18, 0.84, 1.0), 0.032, col, parent)
    prev_e = None
    for f in sorted(set(range(100, 286, 2)) | {102, 155, 165, 210, 255, 276}):
        vis, pos = C.wire_pulse_pos(float(f))
        _, pos_n = C.wire_pulse_pos(min(285.0, float(f) + 1.5))
        tan = Vector(pos_n) - Vector(pos)
        if tan.length > 1e-5:
            e = tan.normalized().to_track_quat("X", "Z").to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((e.x, e.y, e.z), prev_e)
            pulse_root.rotation_euler = Euler(prev_e, "XYZ")
        pulse_root.location = (pos[0], pos[1], pos[2] + 0.0015)
        plight.location = (pos[0], pos[1], pos[2] + 0.024)
        plight.data.energy = 26.0 if (vis and 102 <= f <= 278) else 0.0
        pulse_root.keyframe_insert("location", frame=f); pulse_root.keyframe_insert("rotation_euler", frame=f)
        plight.keyframe_insert("location", frame=f); plight.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((pulse_root, plight, plight.data), interp="LINEAR")
    for ch in [pulse_root, *pulse_root.children]:
        SA.keyframe_visibility(ch, [(102, 280)], total_frames=C.TOTAL_FRAMES)
    return {"mesh": arcs, "root": pulse_root, "light": plight}


def build_cap_flash(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Crisp amber M4 blasting-cap crimp spark needles without blowing out the metallic cap into white."""
    cap_seam = (C.CAP_POS[0] + 0.0016, C.CAP_POS[1], C.CAP_POS[2] + 0.0085)
    flash = _organic_lobe("VFX_CapFlash", 3, (0.0020, 0.0020, 0.0014), 0.16, 1.7, col, mats.get("cap_flash"), parent, cap_seam)
    bm_sp, rng, sp_ranges = bmesh.new(), random.Random(527), []
    for i in range(56):
        az = rng.uniform(-0.8, 3.8) if (i % 3 != 0) else rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(0.32, 1.42)
        dv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        v0 = len(bm_sp.verts)
        if i < 20:
            bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=rng.uniform(0.00024, 0.00050), matrix=Matrix.Translation(dv * rng.uniform(0.003, 0.009)))
        else:
            bmesh.ops.create_cone(
                bm_sp, cap_ends=True, cap_tris=False, segments=5, radius1=0.00005, radius2=rng.uniform(0.00014, 0.00030),
                depth=rng.uniform(0.0030, 0.0115),
                matrix=Matrix.Translation(dv * rng.uniform(0.003, 0.009)) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4(),
            )
        bm_sp.verts.ensure_lookup_table()
        sp_ranges.append((v0, len(bm_sp.verts), dv * rng.uniform(0.014, 0.056) + Vector((0.0, 0.0, rng.uniform(-0.016, -0.005)))))
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sparks = _mesh_obj("VFX_CapSparks", bm_sp, col, mats.get("cap_flash"), parent=parent, loc=cap_seam)
    sk0, sk1 = sparks.shape_key_add(name="Basis", from_mix=False), sparks.shape_key_add(name="Spark_Jet", from_mix=False)
    for v0, v1, shift in sp_ranges:
        for vi in range(v0, v1): sk1.data[vi].co = sk0.data[vi].co + shift

    clight = _point_light("VFX_CapFlash_Light", (cap_seam[0] + 0.006, cap_seam[1], cap_seam[2] + 0.012), (1.0, 0.56, 0.14), 0.012, col, parent)
    for f in sorted(set(range(318, 398, 2)) | {320, 324, 330, 355, 395}):
        g = C.blasting_cap_flash(float(f))
        s = max(0.01, 0.14 + 0.86 * g)
        flash.scale, clight.data.energy = (s, s, s * 0.88), 2.2 * g
        sk1.value = C.clamp((float(f) - 321.0) / 34.0, 0.0, 1.0) ** 0.72
        flash.keyframe_insert("scale", frame=f); sk1.keyframe_insert("value", frame=f); clight.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((flash, sparks.data.shape_keys, clight.data), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(flash, [(320, 392)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sparks, [(321, 358)], total_frames=C.TOTAL_FRAMES)
    return {"mesh": flash, "sparks": sparks, "wisps": [], "light": clight}


def build_rear_backblast_plumes(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Dissipating Beat-4 rear backblast gas + warm sunlit drifting smoke wisps framing the soldier's finale (`1460`)."""
    m_gas, m_wisp, plumes = mats.get("backblast_gas"), mats.get("cap_smoke_wisp", mats.get("backblast_gas")), []
    if m_gas and m_gas.node_tree and "Backblast_Opacity" in m_gas.node_tree.nodes:
        nd = m_gas.node_tree.nodes["Backblast_Opacity"].outputs[0]
        for f, op in ((984, 0.14), (1040, 0.18), (1248, 0.52), (1325, 0.12), (1360, 0.0), (1560, 0.0)):
            nd.default_value = op; nd.keyframe_insert("default_value", frame=f)
    kfs = sorted(set(range(984, C.TOTAL_FRAMES + 1, 12)) | {984, 1245, 1248, 1325, 1360, 1446, 1460, C.TOTAL_FRAMES})
    for idx, (p0, p1, rad, seed) in enumerate((
        ((-0.24,  0.02, 0.18), (-1.45,  0.04, 0.36), (0.38, 0.32, 0.22),  2.1),
        ((-0.34, -0.14, 0.18), (-1.92, -0.24, 0.42), (0.40, 0.34, 0.22),  5.3),
        ((-0.32,  0.18, 0.20), (-1.86,  0.26, 0.42), (0.40, 0.34, 0.22),  8.7),
        ((-0.40,  0.02, 0.22), (-2.18, -0.04, 0.48), (0.42, 0.36, 0.24), 11.4),
        # Drifting sunlit warm smoke wisps rising gracefully past the sandbag berm & behind hero soldier in 1460..1560
        ((-2.65,  0.55, 0.72), (-3.20,  0.72, 1.38), (0.34, 0.28, 0.36), 14.9),
        ((-2.95, -0.58, 0.78), (-3.45, -0.70, 1.48), (0.32, 0.26, 0.34), 19.3),
        ((-4.25,  0.65, 0.96), (-4.60,  0.95, 1.72), (0.42, 0.34, 0.44), 23.7),
        (( 0.02, -0.14, 0.14), (-0.08, -0.08, 0.48), (0.19, 0.16, 0.22), 29.1),
    )):
        is_wisp = (idx >= 4)
        p = _organic_lobe(f"VFX_BackblastPlume_{idx}", 3, rad, 0.34 if is_wisp else 0.26, seed, col, m_wisp if is_wisp else m_gas, parent, p0)
        for f in kfs:
            prog, u_m = C.backblast_gas_progress(float(f)), C.smoothstep(984.0 if not is_wisp else 1245.0, 1560.0, float(f))
            fade = (0.78 + 0.22 * C.smoothstep(1245.0, 1460.0, float(f))) if is_wisp else (1.0 - 0.72 * C.smoothstep(1320.0, 1360.0, float(f)))
            sc = max(0.02, (0.28 + 0.72 * prog) * fade)
            p.location, p.scale = C.lerp3(p0, p1, u_m), (sc, sc * (0.98 + 0.12 * u_m), sc * (1.16 if is_wisp else 0.86))
            p.rotation_euler = Euler((0.0, 0.0, 0.45 * u_m * (1 if idx % 2 == 0 else -1)), "XYZ")
            p.keyframe_insert("location", frame=f); p.keyframe_insert("scale", frame=f); p.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(p, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(p, [(1245, C.TOTAL_FRAMES)] if is_wisp else [(984, 1360)], total_frames=C.TOTAL_FRAMES)
        plumes.append(p)
    return plumes


def build_wood_dust_bursts(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Warm tan sawdust plumes erupting around all 5 tactical birch targets on f=1098..1244."""
    m_dust, bursts = mats.get("wood_splinter_dust", mats.get("backblast_gas")), []
    for idx, (tx, ty, tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg); dx, dy = math.cos(az), math.sin(az); tx_t, ty_t = -dy, dx
        for s_idx, (dr, dt, dz, rad) in enumerate(((0.08, 0.0, 0.00, (0.36, 0.30, 0.44)), (0.14, -0.14, 0.18, (0.28, 0.24, 0.34)), (0.16, 0.14, -0.10, (0.30, 0.26, 0.36)))):
            puff = _organic_lobe(f"VFX_WoodDust_{idx}_{s_idx}", 3, rad, 0.26, 21.0 + idx * 7.1 + s_idx * 3.7, col, m_dust, parent, (tx + dx * dr + tx_t * dt, ty + dy * dr + ty_t * dt, tz + dz))
            for f in sorted(set(range(1096, 1245, 5)) | {1098, 1135, 1158, 1215, 1244}):
                u = C.plywood_shred_progress(float(f) - idx * 1.5 - s_idx * 2.0)
                fade, push = 1.0 - 0.42 * C.smoothstep(1168.0, 1244.0, float(f)), dr + (0.64 + 0.14 * s_idx) * u
                sc = max(0.01, (0.14 + 1.02 * u) * fade)
                puff.location, puff.scale = (tx + dx * push + tx_t * dt * (1.0 + 0.48 * u), ty + dy * push + ty_t * dt * (1.0 + 0.48 * u), tz + dz + 0.20 * u), (sc, sc, sc * 1.12)
                puff.keyframe_insert("location", frame=f); puff.keyframe_insert("scale", frame=f)
            SA.set_fcurve_interp(puff, interp="BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(puff, [(1098, 1244)], total_frames=C.TOTAL_FRAMES)
            bursts.append(puff)
    return bursts
