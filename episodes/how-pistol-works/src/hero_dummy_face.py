"""hero_dummy_face.py — Anatomical Skin Masks, Continuous Sculpted Eyebrows, Wide-Eyed Lids & Cap Crown Seams/Recess (<= 260 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import pistol_contract as C


def _build_continuous_brows(brows_obj: Any, body_bvh: BVHTree) -> None:
    """Build 52 feathered overlapping dark-brown hair-strand cards per brow (tapered outer tail, zero vinyl sticker edge!)."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    specs = (
        (0.0145, 0.0560, 0.6788, 0.56, 0.0028, 0.0054, 0.0020, 1.0),
        (-0.0008, -0.0465, 0.6818, 0.56, 0.0029, 0.0055, 0.0020, -1.0),
    )
    vert_meta: list[tuple[Any, float, float, float]] = []

    def _project_pt(px: float, pz: float, lift: float) -> Vector:
        hloc, hnorm, _, _ = body_bvh.ray_cast(Vector((px, -0.22, pz)), Vector((0.0, 1.0, 0.0)))
        if hloc is None:
            hloc, hnorm, _, _ = body_bvh.find_nearest(Vector((px, -0.145, pz)), 0.04)
        if hloc is not None:
            out_n = -hnorm.normalized() if hnorm.y > 0.0 else hnorm.normalized()
            if out_n.y > -0.25:
                out_n = Vector((out_n.x, -0.85, out_n.z)).normalized()
            return hloc + out_n * lift
        return Vector((px, -0.145 - lift, pz))

    def _arch_z(u: float, z_base: float, u_pk: float, amp: float) -> float:
        arch = amp * math.sin(math.pi * C.clamp(u / max(0.05, u_pk), 0.0, 1.0)) if u <= u_pk else amp * math.cos(0.5 * math.pi * C.clamp((u - u_pk) / max(0.05, 1.0 - u_pk), 0.0, 1.0))
        return z_base + arch - 0.0008 * (C.smoothstep(0.72, 1.0, u) ** 1.3)

    n_cards, n_seg, feather_vals, rand_vals = 64, 4, [], []
    for x0, x1, z_base, u_pk, amp, h0, h1, sgn in specs:
        for k in range(n_cards):
            u = (k + 0.28 + 0.44 * ((k * 7) % 5) / 4.0) / float(n_cards)
            row_f = (((k * 5 + 1) % 5) / 4.0 - 0.5) * 1.24  # Staggered vertical scatter [-0.62..+0.62]
            px0, zc0 = x0 + (x1 - x0) * u, _arch_z(u, z_base, u_pk, amp)
            half_h = (h0 + (h1 - h0) * (u ** 1.35)) * (0.82 + 0.18 * math.sin(math.pi * min(1.0, u * 1.06)))
            pz0 = zc0 + row_f * half_h * 0.88
            ang = math.radians(54.0 * (1.0 - u) ** 1.40 + 8.0 - 18.0 * C.smoothstep(0.66, 1.0, u) + 7.5 * ((((k * 11) % 7) / 3.0) - 1.0))
            ln = (0.0074 + 0.0024 * math.sin(math.pi * u)) * (1.0 - 0.30 * C.smoothstep(0.68, 1.0, u))
            wd = (0.00175 + 0.00050 * ((k * 5) % 3) / 2.0) * (1.0 - 0.34 * C.smoothstep(0.64, 1.0, u))
            dx_h, dz_h = sgn * math.cos(ang), math.sin(ang)
            nx_h, nz_h, base_lift = -dz_h * sgn, dx_h * sgn, 0.00075 + 0.00040 * ((k % 3) / 2.0)
            env_f = (0.74 + 0.26 * C.smoothstep(0.0, 0.22, u)) * (1.0 - 0.36 * C.smoothstep(0.72, 1.0, u)) * (1.0 - 0.26 * C.smoothstep(0.32, 0.66, abs(row_f)))
            s_rnd = ((k * 13 + (3 if sgn > 0 else 7)) % 11) / 10.0
            rows_v: list[tuple[Any, Any]] = []
            for iseg in range(n_seg + 1):
                t = iseg / float(n_seg)
                hw = 0.5 * wd * (0.64 + 0.46 * math.sin(math.pi * min(1.0, t * 1.05))) * (1.0 - 0.86 * (t ** 1.7))
                cx, cz, lf = px0 + dx_h * ln * t, pz0 + dz_h * ln * t - 0.0006 * (t * t), base_lift + 0.00048 * math.sin(0.85 * math.pi * t)
                vl, vr = bm.verts.new(_project_pt(cx - nx_h * hw, cz - nz_h * hw, lf)), bm.verts.new(_project_pt(cx + nx_h * hw, cz + nz_h * hw, lf))
                vert_meta.extend(((vl, cx - nx_h * hw, cz - nz_h * hw, lf), (vr, cx + nx_h * hw, cz + nz_h * hw, lf)))
                feather_vals.extend((env_f, env_f)); rand_vals.extend((s_rnd, s_rnd)); rows_v.append((vl, vr))
            for iseg in range(n_seg):
                t0, t1 = iseg / float(n_seg), (iseg + 1) / float(n_seg)
                a0, b0 = rows_v[iseg]; a1, b1 = rows_v[iseg + 1]
                f = bm.faces.new((a0, b0, b1, a1) if sgn > 0 else (a0, a1, b1, b0)); f.smooth = True
                for lp, uv_val in zip(f.loops, ((0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1)) if sgn > 0 else ((0.0, t0), (0.0, t1), (1.0, t1), (1.0, t0))):
                    lp[uv_lay].uv = uv_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old_me, old_mats = brows_obj.data, list(brows_obj.data.materials)
    me = bpy.data.meshes.new(f"{brows_obj.name}_StrandMesh")
    for m in old_mats: me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    me.attributes.new("BrowFeather", "FLOAT", "POINT").data.foreach_set("value", feather_vals)
    me.attributes.new("StrandRand", "FLOAT", "POINT").data.foreach_set("value", rand_vals)
    brows_obj.data = me
    if old_me and old_me.users == 0: bpy.data.meshes.remove(old_me)

    brows_obj.shape_key_add(name="Basis", from_mix=False)
    sk_br = brows_obj.shape_key_add(name="ShockedArch", from_mix=False)
    for idx, (_, px, pz, lift) in enumerate(vert_meta):
        cx = 0.036 if px >= 0.0 else -0.024
        arch_lift = 0.0042 + 0.0026 * math.exp(-(((px - cx) / 0.025) ** 2))
        sk_br.data[idx].co = _project_pt(px, pz + arch_lift, lift + 0.00025)


def clean_face_expression(body_obj: Any, brows_obj: Any, lashes_obj: Any, teeth_obj: Any) -> None:
    """Anatomical Lip/Blush/Jaw/TZone skin masks, wide-eyed lids SK, feathered strand brows & notched teeth."""
    if body_obj is None:
        return
    me_b = body_obj.data
    body_bvh = BVHTree.FromPolygons([v.co for v in me_b.vertices], [list(p.vertices) for p in me_b.polygons])

    # 1. Smooth anatomical skin masks on Dummy_Body: LipMask, BlushMask, JawMask & TZoneMask (specular breakup)
    att_lip = me_b.attributes.get("LipMask") or me_b.attributes.new("LipMask", "FLOAT", "POINT")
    att_blu = me_b.attributes.get("BlushMask") or me_b.attributes.new("BlushMask", "FLOAT", "POINT")
    att_jaw = me_b.attributes.get("JawMask") or me_b.attributes.new("JawMask", "FLOAT", "POINT")
    att_tz = me_b.attributes.get("TZoneMask") or me_b.attributes.new("TZoneMask", "FLOAT", "POINT")
    for i, v in enumerate(me_b.vertices):
        p = v.co
        wx = 1.0 - C.smoothstep(0.015, 0.026, abs(p.x - 0.004))
        wy = C.smoothstep(-0.135, -0.146, p.y)
        wz = C.smoothstep(0.583, 0.590, p.z) * (1.0 - C.smoothstep(0.607, 0.614, p.z))
        att_lip.data[i].value = float(C.clamp(wx * wy * wz, 0.0, 1.0))
        chk_l = math.exp(-(((p.x - 0.044) / 0.025) ** 2 + ((p.z - 0.634) / 0.020) ** 2)) * C.smoothstep(-0.102, -0.130, p.y)
        chk_r = math.exp(-(((p.x + 0.032) / 0.025) ** 2 + ((p.z - 0.637) / 0.020) ** 2)) * C.smoothstep(-0.102, -0.130, p.y)
        nose = math.exp(-(((p.x - 0.006) / 0.015) ** 2 + ((p.z - 0.634) / 0.017) ** 2)) * C.smoothstep(-0.136, -0.155, p.y)
        ears = C.smoothstep(0.060, 0.073, abs(p.x)) * C.smoothstep(0.612, 0.634, p.z) * (1.0 - C.smoothstep(0.666, 0.684, p.z))
        att_blu.data[i].value = float(C.clamp(max(chk_l * 0.82, chk_r * 0.82, nose * 0.90, ears * 1.0), 0.0, 1.0))
        jaw = C.smoothstep(0.612, 0.586, p.z) * C.smoothstep(0.556, 0.576, p.z) * C.smoothstep(-0.088, -0.125, p.y) * (1.0 - C.smoothstep(0.040, 0.062, abs(p.x - 0.005)))
        att_jaw.data[i].value = float(C.clamp(jaw * (1.0 - att_lip.data[i].value), 0.0, 1.0))
        fore = math.exp(-(((p.x - 0.006) / 0.036) ** 2 + ((p.z - 0.688) / 0.018) ** 2)) * C.smoothstep(-0.118, -0.138, p.y)
        chin = math.exp(-(((p.x - 0.005) / 0.018) ** 2 + ((p.z - 0.568) / 0.014) ** 2)) * C.smoothstep(-0.124, -0.144, p.y)
        att_tz.data[i].value = float(C.clamp(max(fore * 0.85, nose * 1.0, chk_l * 0.55, chk_r * 0.55, chin * 0.70), 0.0, 1.0))

    # 2. StartledWideEyes shape key on Dummy_Body (+2.4mm upper lid lift framing centered brown irises naturally!)
    if me_b.shape_keys is None:
        body_obj.shape_key_add(name="Basis", from_mix=False)
    sk_eye = body_obj.shape_key_add(name="StartledWideEyes", from_mix=False)
    for i, v in enumerate(me_b.vertices):
        co = v.co.copy()
        for cx, cy, cz in ((0.0350, -0.1197, 0.6634), (-0.0212, -0.1236, 0.6669)):
            dx, dz = co.x - cx, co.z - cz
            if abs(dx) < 0.018 and co.y < cy - 0.001:
                wx = math.exp(-((dx / 0.0098) ** 2))
                if 0.0005 <= dz <= 0.0160:
                    wz = max(0.0, math.sin(math.pi * C.clamp((dz - 0.0005) / 0.0155, 0.0, 1.0))) ** 0.75
                    co.z += 0.0024 * wx * wz
                    co.y += 0.0004 * wx * wz
                elif -0.0085 <= dz < 0.0005:
                    wz = math.sin(math.pi * C.clamp((dz + 0.0085) / 0.0090, 0.0, 1.0))
                    co.z -= 0.0006 * wx * wz
        sk_eye.data[i].co = co

    # 3. Replace fragmented notched brows with feathered dark-brown hair-strand eyebrows
    if brows_obj is not None:
        _build_continuous_brows(brows_obj, body_bvh)

    # 4. Refine subtle crisp upper eyelashes (keep natural dark-brown upper lash margin visible, remove lower clutter)
    if lashes_obj is not None:
        bm_l = bmesh.new(); bm_l.from_mesh(lashes_obj.data)
        del_l = [f for f in bm_l.faces if f.calc_center_median().z < (0.6630 if f.calc_center_median().x > 0 else 0.6665)]
        if del_l:
            bmesh.ops.delete(bm_l, geom=del_l, context="FACES")
        for v in bm_l.verts:
            z0 = 0.6685 if v.co.x > 0 else 0.6720
            v.co.z = z0 + (v.co.z - z0) * 0.72
            v.co.y -= 0.00035
        bm_l.to_mesh(lashes_obj.data); bm_l.free(); lashes_obj.data.update()
        nv_l = len(lashes_obj.data.vertices)
        (lashes_obj.data.attributes.get("BrowFeather") or lashes_obj.data.attributes.new("BrowFeather", "FLOAT", "POINT")).data.foreach_set("value", [0.85] * nv_l)
        (lashes_obj.data.attributes.get("StrandRand") or lashes_obj.data.attributes.new("StrandRand", "FLOAT", "POINT")).data.foreach_set("value", [0.35] * nv_l)

    # 5. Trim side molar slivers & sculpt subtle individual interdental tooth notches on front Dummy_Teeth
    if teeth_obj is not None:
        bm_t = bmesh.new(); bm_t.from_mesh(teeth_obj.data)
        del_t = [f for f in bm_t.faces if (c := f.calc_center_median()).x > 0.0155 or c.x < -0.0135 or c.y > -0.118]
        if del_t:
            bmesh.ops.delete(bm_t, geom=del_t, context="FACES")
        for v in bm_t.verts:
            v.co.y += 0.0014
            if v.co.y < -0.128 and -0.014 <= v.co.x <= 0.015:
                # Subtle periodic interdental grooves (6.0mm central incisors / canines)
                phase = abs(math.sin(math.pi * (v.co.x - 0.001) / 0.0058))
                groove = (1.0 - C.smoothstep(0.0, 0.24, phase)) * 0.00065
                v.co.y += groove
                if 0.594 <= v.co.z <= 0.601:
                    v.co.z += (0.00045 if v.co.z > 0.5975 else -0.00045) * (1.0 - C.smoothstep(0.0, 0.24, phase))
        bm_t.to_mesh(teeth_obj.data); bm_t.free(); teeth_obj.data.update()


def recess_cap_hole_crown(
    body_obj: Any, hloc: Vector, n_loc: Vector, rad: float, depth: float,
    sk_name: str = "HeadEntryCavity", open_frame: int = 1464,
) -> None:
    """Cylindrically indent Dummy_Body via timed shape key so head stays 100% smooth until bullet impact frame."""
    import studio_animation as SA
    me = body_obj.data
    if me.shape_keys is None:
        body_obj.shape_key_add(name="Basis", from_mix=False)
    sk = body_obj.shape_key_add(name=sk_name, from_mix=False)
    n_unit, r_inner = n_loc.normalized(), rad * 0.68
    for i, v in enumerate(me.vertices):
        co = v.co.copy()
        dv = co - hloc
        d_n = dv.dot(n_unit)
        if abs(d_n) <= 0.032:
            r_tan = (dv - n_unit * d_n).length
            if r_tan < rad:
                w = 1.0 if r_tan <= r_inner else (1.0 - C.smoothstep(r_inner, rad, r_tan))
                co -= n_unit * (depth * w)
        sk.data[i].co = co
    for f, val in ((1, 0.0), (max(1, open_frame - 1), 0.0), (open_frame, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sk.value = val; sk.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(me.shape_keys, interp="CONSTANT", data_paths=(f'key_blocks["{sk_name}"].value',))


def build_cap_seams_and_stitching(crown_o: Any, mat_stitch: Any, mat_burn: Any, mat_cap_red: Any, col: Any, cap_rig: Any) -> Any:
    """Add twin-row 6-panel stitched seams, 6 embroidered ventilation eyelets, flush red squatchee button & 5 bill stitch rows."""
    bm = bmesh.new()
    apex_z = max(v.co.z for v in crown_o.data.vertices)

    def _add_cord(samples: list[tuple[Vector, Vector]], rad: float, lift: float, mat_idx: int = 0) -> None:
        rings = []
        for idx, (cl, n) in enumerate(samples):
            c = cl + n * lift
            p_prev, p_next = samples[max(idx - 1, 0)][0], samples[min(idx + 1, len(samples) - 1)][0]
            t_vec = (p_next - p_prev).normalized() if (p_next - p_prev).length > 1e-6 else Vector((1.0, 0.0, 0.0))
            b = n.cross(t_vec)
            b = b.normalized() if b.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            rings.append([bm.verts.new(c + b * (rad * math.cos(a)) + n * (rad * 0.55 * math.sin(a))) for a in (0.0, 1.047, 2.094, 3.1416, 4.189, 5.236)])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(6):
                f = bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k]))
                f.smooth, f.material_index = True, mat_idx

    # Twin-row topstitched 6-panel crown seams (begin cleanly tucked under squatchee button perimeter!)
    for p_i in range(6):
        ang = math.radians(p_i * 60.0)
        for off_deg in (-1.3, 1.3):
            ca, sa = math.sin(ang + math.radians(off_deg)), -math.cos(ang + math.radians(off_deg))
            samples: list[tuple[Vector, Vector]] = []
            for k in range(2, 25):
                u = k / 24.0
                p = Vector((0.084 * math.sin(0.5 * math.pi * u) * ca, 0.017 + 0.092 * math.sin(0.5 * math.pi * u) * sa, 0.012 + (apex_z - 0.012) * math.cos(0.5 * math.pi * u)))
                ok, cl, cn, _ = crown_o.closest_point_on_mesh(p)
                if not ok or cl.y < -0.096:
                    continue
                n = cn.normalized() if cn.length > 1e-5 else Vector((0.0, 0.0, 1.0))
                if n.dot(Vector((cl.x, cl.y - 0.017, cl.z))) < 0.0:
                    n = -n
                samples.append((cl, n))
            if len(samples) >= 2:
                _add_cord(samples, 0.00072, 0.00032, 0)

    # 6 physical embroidered ventilation eyelets (centered in each crown panel: dark inner bore + plump stitched torus ring!)
    for p_i in range(6):
        ang = math.radians(p_i * 60.0 + 30.0)
        p_eye = Vector((0.072 * math.sin(ang), 0.017 - 0.078 * math.cos(ang), apex_z * 0.62))
        ok, cl, cn, _ = crown_o.closest_point_on_mesh(p_eye)
        if not ok or cl.y < -0.092:
            continue
        n = cn.normalized() if cn.length > 1e-5 else Vector((0.0, 0.0, 1.0))
        if n.dot(Vector((cl.x, cl.y - 0.017, cl.z))) < 0.0:
            n = -n
        u_a = n.cross(Vector((0.0, 0.0, 1.0)))
        u_a = u_a.normalized() if u_a.length > 1e-4 else Vector((1.0, 0.0, 0.0))
        v_a = n.cross(u_a).normalized()
        c_dk = bm.verts.new(cl + n * 0.00025)
        dk_r = [bm.verts.new(cl + (u_a * math.cos(2.0 * math.pi * j / 12.0) + v_a * math.sin(2.0 * math.pi * j / 12.0)) * 0.0021 + n * 0.00035) for j in range(12)]
        for j in range(12):
            fd = bm.faces.new((c_dk, dk_r[j], dk_r[(j + 1) % 12])); fd.smooth, fd.material_index = True, 1
        t_rings = []
        for j in range(16):
            th = 2.0 * math.pi * j / 16.0
            rad_d = u_a * math.cos(th) + v_a * math.sin(th)
            ctr_t = cl + rad_d * 0.0031 + n * 0.00055
            t_rings.append([bm.verts.new(ctr_t + rad_d * (0.0011 * math.cos(a)) + n * (0.00085 * math.sin(a))) for a in (0.0, 1.047, 2.094, 3.1416, 4.189, 5.236)])
        for j in range(16):
            r0, r1 = t_rings[j], t_rings[(j + 1) % 16]
            for k in range(6):
                ft = bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k])); ft.smooth, ft.material_index = True, 0

    # 5 crisp concentric curved visor/bill stitch rows (clamped strictly to front bill y<-0.100, +0.62mm proud -> ZERO smudges!)
    for row_r in (0.112, 0.123, 0.135, 0.147, 0.159):
        samples = []
        for k in range(23):
            th = -0.96 + 1.92 * k / 22.0
            rx, ry = 0.068 * math.sin(th), -row_r + 0.025 * (1.0 - math.cos(th))
            ok, hl, hn, _ = crown_o.ray_cast(Vector((rx, ry, 0.080)), Vector((0.0, 0.0, -1.0)))
            if not ok or hl.y >= -0.100:
                continue
            n = hn.normalized() if hn.length > 1e-5 else Vector((0.0, 0.0, 1.0))
            if n.z < 0.0:
                n = -n
            samples.append((hl, n))
        if len(samples) >= 2:
            _add_cord(samples, 0.00044, 0.00062, 0)

    # Flush fabric-covered red twill squatchee top button embedded directly into raycast crown apex (ZERO stem/gap!)
    ok_ap, ap_loc, _, _ = crown_o.ray_cast(Vector((0.0, 0.0175, apex_z + 0.05)), Vector((0.0, 0.0, -1.0)))
    ap_pt = ap_loc if ok_ap else Vector((0.0, 0.0175, apex_z))
    res = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.0074)
    btn_vs = set(res["verts"])
    for v in res["verts"]:
        v.co = Vector((ap_pt.x + v.co.x, ap_pt.y + v.co.y, ap_pt.z - 0.0010 + v.co.z * 0.36))
    for f in bm.faces:
        if all(v in btn_vs for v in f.verts):
            f.material_index = 2
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Cap_PanelSeams_Mesh")
    for m in (mat_stitch, mat_burn, mat_cap_red or mat_stitch):
        if m is not None:
            me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("Cap_PanelSeams", me)
    ob.parent, ob.visible_shadow = cap_rig, False
    col.objects.link(ob)
    return ob


def split_glasses_frame_and_lenses(glasses_obj: Any, m_frame: Any, m_lens: Any) -> None:
    """Assign satin acetate frame + convex 6-base-curve optical lenses (sky glint!), seat on nose bridge & smooth bevel."""
    bm = bmesh.new(); bm.from_mesh(glasses_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.faces.ensure_lookup_table()
    vis, islands = set(), []
    for f in bm.faces:
        if f.index in vis: continue
        st, isl = [f], []
        vis.add(f.index)
        while st:
            cf = st.pop(); isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis: vis.add(nf.index); st.append(nf)
        islands.append(isl)
    lens_verts = set()
    for isl in islands:
        pts = [v.co for f in isl for v in f.verts]
        x0, x1, y0, y1, z0, z1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)
        is_lens = (55 <= len(isl) <= 180 and abs(x0) < 0.072 and abs(x1) < 0.072 and (y1 - y0) < 0.026 and (z1 - z0) > 0.022 and y1 < -0.100)
        mi = 1 if is_lens else 0
        for f in isl: f.material_index, f.smooth = mi, True
        if is_lens:
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            rx, rz = max(0.015, 0.5 * (x1 - x0)), max(0.012, 0.5 * (z1 - z0))
            for v in {vv for f in isl for vv in f.verts}:
                r2 = min(1.0, ((v.co.x - cx) / rx) ** 2 + ((v.co.z - cz) / rz) ** 2)
                v.co.y -= 0.0024 * (1.0 - r2)  # Subtle convex optical lens bow to catch blue sky/cloud glint!
                lens_verts.add(v)
    for v in bm.verts:
        if v not in lens_verts and abs(v.co.x) < 0.018 and v.co.y < -0.132:
            bw = 1.0 - C.smoothstep(0.004, 0.018, abs(v.co.x))
            v.co.y += 0.0018 * bw
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{glasses_obj.name}_SplitMesh")
    for m in (m_frame, m_lens):
        if m is not None: me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    old = glasses_obj.data; glasses_obj.data = me; bpy.data.meshes.remove(old)
    glasses_obj.visible_shadow = False
    sub = glasses_obj.modifiers.new("GlassesSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
